"""Run: PYTHONPATH=simulator/src python3.12 -B tests/simulator/integration/diag_step14.py."""

import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from time import perf_counter

import numpy as np

import diag_step13 as step13
from energy5g_sim import Core, CoreControl, __version__, load
from energy5g_sim.link import rsrp_from_loss, sinr_matrix, spectral_eff
from energy5g_sim.propagation.channel import InHOfficeChannel
from energy5g_sim.propagation.fields import place_cells
from energy5g_sim.state import Mode

OUT = step13.OUT.with_name("step14")
LOADS = (0.2, 0.5, 0.8)
PCTS = (1, 5, 10, 25, 50, 75, 90)
RATIO_FIELDS = (
    "expiry_window_buffer", "expiry_any_eligible_ho", "expiry_selected_ho_eligible",
    "reattach_to_start_rsrp_best", "reattach_to_old_serving", "reattached",
)
SOURCE_FIELDS = ("load", "direction", "seed")
WEAK_FIELDS = (*SOURCE_FIELDS, "step", "ue", "serving", "sinr_db", "best_cell",
               "best_sinr_if_other_db", "second_cell", "second_sinr_db", "delta_top2_rsrp_db",
               "x_m", "y_m", "serving_d2d_m", "strongest_interferer", "interference_total_dbm",
               "interference_strongest_dbm", "interference_rest_dbm", "u_prev_interferers_mean")
ANOMALY_FIELDS = (*SOURCE_FIELDS, "step", "ue", "kind", "detail")
EXPECTED_RLF = {"start_instant_sinr_ge_theta", "expiry_window_out_mean_ge_theta"}
INTERFERENCE_METRICS = (
    "interference_total_dbm", "interference_strongest_dbm", "interference_rest_dbm",
    "u_prev_interferers_mean",
)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class Trace(step13.Trace):
    def __init__(self, core, cfg):
        super().__init__(core, cfg)
        self.post_sinr = np.full_like(self.sinr, np.nan)
        self.window_ready = np.zeros(self.sinr.shape[0], dtype=np.int32)
        self.window_low = np.zeros_like(self.window_ready)
        self.anomalies = []
        ue, cell = core._ue, core._cell
        assert np.all(ue.serving >= 0) and np.all(cell.mode == Mode.on)
        assert np.all(cell.u_prev_ratio == 0)
        values = [serving_sinr(ue.rsrp_dbm, cell.u_prev_ratio, cfg, ue.serving),
                  serving_sinr(ue.rsrp_dbm, np.full_like(cell.u_prev_ratio, 0.75), cfg, ue.serving)]
        np.testing.assert_array_equal(values[0], ue.sinr_db)
        self.reset_sinr = values

    def capture(self, code, offset, value):
        super().capture(code, offset, value)
        ue, cell = self.core._ue, self.core._cell
        slot = self.step
        self.post_sinr[slot] = ue.sinr_db
        conn = ue.serving >= 0
        invalid = (~np.isfinite(ue.sinr_db) | ~np.isfinite(ue.latency_ms)) & conn
        invalid |= (~np.isnan(ue.sinr_db) | ~np.isnan(ue.latency_ms)) & ~conn
        if invalid.any():
            for user in np.flatnonzero(invalid):
                self.anomalies.append(dict(step=slot, ue=user, kind="unexpected_ue_sample",
                                           detail=f"serving={ue.serving[user]}"))
        if not (np.isfinite(ue.rsrp_dbm).all() and np.isfinite(cell.u_prev_ratio).all()
                and ((0 <= cell.u_prev_ratio) & (cell.u_prev_ratio <= 1)).all()):
            self.anomalies.append(dict(step=slot, kind="invalid_radio_input", detail="RSRP/u_prev"))
        ready = conn & (ue.hist_len == self.w_out)
        self.window_ready[slot] = ready.sum()
        self.window_low[slot] = (ue.sinr_hist_db[ready].mean(axis=1) < self.theta).sum()


def serving_sinr(rsrp, util, cfg, serving=None):
    if serving is None:
        serving = rsrp.argmax(axis=1)
    matrix = sinr_matrix(rsrp, util, cfg.scs_khz, cfg.nf_db)
    return matrix[np.arange(serving.size), serving]


def design_grid(cfg):
    cell_pos = place_cells(cfg)
    x = (np.arange(200) + 0.5) * cfg.room_size_m[0] / 200
    y = (np.arange(50) + 0.5) * cfg.room_size_m[1] / 50
    xx, yy = np.meshgrid(x, y, indexing="ij")
    ue_pos = np.column_stack((xx.ravel(), yy.ravel(), np.full(xx.size, cfg.ue_group_h_ut_m[0])))
    loss = InHOfficeChannel(cfg).median_loss_db(cell_pos, ue_pos)
    n = len(cell_pos)
    rsrp = rsrp_from_loss(np.full(n, cfg.layer_tx_max_dbm[0]), np.full(n, Mode.on), cfg.n_rb, loss)
    values = serving_sinr(rsrp, np.full(n, 0.75), cfg)
    eta = spectral_eff(values, cfg.se_alpha, cfg.se_snr_min_db, cfg.se_max_bps_hz)
    return values, eta.size / np.sum(1.0 / eta)


def dbm(mw):
    return 10 * np.log10(mw, where=mw > 0, out=np.full_like(mw, np.nan))


def extract_radio(trace):
    """Extract source powers in batches. Zero mW has no finite dBm value."""
    weak = []
    stats = np.zeros((len(INTERFERENCE_METRICS), 7))
    stats[:, 5], stats[:, 6] = np.inf, -np.inf
    cells = trace.core._cell.pos_m[:, :2]
    cfg = trace.cfg
    for first in range(1, trace.step + 1, 500):
        slots = slice(first, first + 500)
        step, user = np.where(trace.serving[slots] >= 0)
        step += first
        rsrp = trace.rsrp[step, user]
        serving = trace.serving[step, user]
        row = np.arange(user.size)
        order = np.argsort(-rsrp, axis=1, kind="stable")
        best, second = order[:, 0], order[:, 1]
        top = np.where(best == serving, second, best)
        util = trace.u_prev[step]
        weighted = np.power(10, rsrp / 10) * util
        strongest = weighted[row, top].copy()
        weighted[row, serving] = 0
        total = weighted.sum(axis=1)
        weighted[row, top] = 0
        rest = weighted.sum(axis=1)
        np.testing.assert_allclose(total, strongest + rest, rtol=1e-12, atol=0)
        other_util = (util.sum(axis=1) - util[row, serving]) / (len(cells) - 1)
        power = (dbm(total), dbm(strongest), dbm(rest), other_util)
        for metric, values in enumerate(power):
            finite = values[np.isfinite(values)]
            power_mw = (total, strongest, rest)[metric].sum() if metric < 3 else 0
            stats[metric, :5] += (values.size, finite.size, finite.sum(), (finite**2).sum(), power_mw)
            if finite.size:
                stats[metric, 5] = min(stats[metric, 5], finite.min())
                stats[metric, 6] = max(stats[metric, 6], finite.max())
        sinr = trace.post_sinr[step, user]
        weak_rows = np.flatnonzero(sinr < cfg.sinr_min_db)
        if weak_rows.size == 0:
            continue
        step, user = step[weak_rows], user[weak_rows]
        xy = trace.pos[step, user]
        s = serving[weak_rows]
        d2d = np.hypot(*(xy - cells[s]).T)
        alt_sinr = np.empty((weak_rows.size, len(cells)))
        # Each row needs the utilization from its own physics step.
        for k in np.unique(step):
            at_step = np.flatnonzero(step == k)
            alt_sinr[at_step] = sinr_matrix(
                rsrp[weak_rows[at_step]], trace.u_prev[k], cfg.scs_khz, cfg.nf_db
            )
        w = np.arange(weak_rows.size)
        b, c = best[weak_rows], second[weak_rows]
        np.testing.assert_allclose(alt_sinr[w, s], sinr[weak_rows], rtol=0, atol=1e-10)
        weak.extend(zip(step, user, s, sinr[weak_rows], b,
                        np.where(b == s, np.nan, alt_sinr[w, b]), c, alt_sinr[w, c],
                        rsrp[weak_rows, b] - rsrp[weak_rows, c], xy[:, 0], xy[:, 1], d2d,
                        top[weak_rows], *(values[weak_rows] for values in power)))
    return stats, weak


def run_episode(args):
    cfg, load_ratio, seed = args
    meta = dict(load=load_ratio, direction="B", seed=seed)
    cfg = replace(cfg, load_profile_ratios=(load_ratio,))
    started = perf_counter()
    core = Core()
    core.reset(cfg, seed)
    trace = Trace(core, cfg)
    size = len(core._cell.mode)
    control = CoreControl(np.zeros(size, dtype=bool),
                          np.full(size, cfg.layer_tx_max_dbm[0], dtype=np.float64))
    clock, tool, code = sys.monitoring, 3, Core._physics.__code__
    clock.use_tool_id(tool, "energy5g-step14")
    clock.register_callback(tool, clock.events.PY_RETURN, trace.capture)
    clock.set_local_events(tool, code, clock.events.PY_RETURN)
    results = []
    try:
        while True:
            result = core.step(control)
            results.append((result.events, vars(result.kpi), trace.step))
            if result.truncated:
                break
            assert not result.terminated
    finally:
        clock.set_local_events(tool, code, 0)
        clock.register_callback(tool, clock.events.PY_RETURN, None)
        clock.free_tool_id(tool)
    assert trace.step == core._episode_steps and result.obs.sim_time_s == cfg.episode_length_s
    ep = step13.Episode(seed, trace)
    for events, kpi, step in results:
        ep.consume(events, kpi, step)
    for step, user in trace.disconnects:
        ep.flag("serving_transition_without_drop_event", step, user)
    end = next(e for e in result.events if e["ev"] == "episode_end")
    if any(ep.counts[k] != end[f"drop_{k}"] for k in "abc"):
        ep.flag("episode_end_vs_drop_events", trace.step)
    if (len(ep.a), len(ep.b)) != (end["drop_a"], end["drop_b"]):
        ep.flag("diagnostic_rows_vs_episode_end", trace.step)

    conn = trace.serving[1:] >= 0
    latency = np.concatenate(core._episode_kpi._latency_samples)
    sinr = trace.post_sinr[1:][conn]
    assert latency.size == sinr.size and np.isfinite(sinr).all() and np.isfinite(latency).all()
    assert float(latency.mean()) == end["latency_mean_ms"]
    assert float(np.percentile(latency, 95)) == end["latency_p95_ms"]
    assert cfg.se_alpha > 0 and cfg.se_snr_min_db == -10 and cfg.latency_cap_ms == 500
    stats, weak = extract_radio(trace)
    assert len(weak) == np.count_nonzero(sinr < -8) and np.all(stats[:, 0] == sinr.size)
    eligible = trace.window_ready > 0
    connected_counts = conn.sum(axis=1)
    row = {
        **meta, "status": "measured", "n_ue": end["n_ue"],
        **{f"drop_{k}": ep.counts[k] for k in "abc"}, "ue_with_drop": len(ep.dropped_users),
        "drop_per_ue_pct": 100 * sum(ep.counts.values()) / end["n_ue"],
        "latency_mean_ms": end["latency_mean_ms"], "latency_p95_ms": end["latency_p95_ms"],
        "latency_samples": latency.size, "sinr_samples": sinr.size,
        "latency_cap_samples": int(np.count_nonzero(latency == cfg.latency_cap_ms)),
        "eta_zero_samples": int(np.count_nonzero(sinr < cfg.se_snr_min_db)),
        "window_eligible_steps": np.count_nonzero(eligible),
        "window_ready_samples": int(trace.window_ready.sum()),
        "window_low_samples": int(trace.window_low.sum()),
        "window_low_eligible_time_pct": 100 * np.mean(
            trace.window_low[eligible] / trace.window_ready[eligible]),
        "window_low_conn_time_pct": 100 * np.mean(trace.window_low[1:] / connected_counts),
        "runtime_s": perf_counter() - started,
    }
    issues = [{**meta, **r} for r in [*ep.anomalies, *trace.anomalies]]
    print(f"{load_ratio:g} B seed {seed}: a/b/c={ep.counts['a']}/{ep.counts['b']}/{ep.counts['c']}"
          f" | low SINR samples={len(weak)} | {row['runtime_s']:.1f}s", flush=True)
    return row, sinr, latency, trace.reset_sinr, stats, weak, ep.a, issues


def sinr_summary(values):
    return {
        **{f"sinr_p{p}_db": float(v) for p, v in zip(PCTS, np.percentile(values, PCTS))},
        **{f"sinr_lt_{name}_pct": 100 * np.mean(values < threshold)
           for name, threshold in (("m10", -10), ("m8", -8), ("m6", -6), ("0", 0))},
    }


def cdf(meta, values):
    bins = np.arange(math.floor(values.min()), math.floor(values.max()) + 2)
    counts, _ = np.histogram(values, bins=bins)
    return [dict(**meta, bin_low_db=low, bin_high_db=high, count=count,
                 cumulative_count=total, cdf=float(total / values.size))
            for low, high, count, total in zip(bins[:-1], bins[1:], counts, counts.cumsum())]


def distribution(meta, metric, values):
    pct = dict(zip((f"p{p}" for p in PCTS), np.percentile(values, PCTS)))
    return dict(**meta, metric=metric, n=len(values), mean=values.mean(), min=values.min(),
                max=values.max(), std=values.std(), **pct,
                pct_below_design_min=100 * np.mean(values < -4.87),
                pct_above_design_max=100 * np.mean(values > 13.13))


def interference_summary(meta, stats):
    for metric, (n, n_finite, total, square, mw, lo, hi) in zip(INTERFERENCE_METRICS, stats):
        mean = total / n_finite if n_finite else None
        yield dict(**meta, metric=metric, samples=int(n), finite_samples=int(n_finite),
                   zero_power_samples=int(n - n_finite) if metric.endswith("dbm") else None,
                   mean=mean, std=np.sqrt(max(0, square / n_finite - mean**2)) if n_finite else None,
                   min=lo if n_finite else None, max=hi if n_finite else None,
                   dbm_of_mean_mw=10 * np.log10(mw / n) if mw else None)


def drop_summary(meta, drops):
    values = np.array([float(row["start_snr_minus_sinr_db"]) for row in drops])
    count = len(drops)
    row = {**meta, "drop_a": count}
    for k in RATIO_FIELDS:
        numerator = sum(
            d[k] == "True" if isinstance(d[k], str) else bool(d[k]) for d in drops
        )
        row[f"{k}_count"] = numerator
        row[f"{k}_pct"] = 100 * numerator / count if count else None
    pct = np.percentile(values, (10, 50, 90)) if count else (None, None, None)
    row.update(start_snr_minus_sinr_mean_db=values.mean() if count else None,
               **{f"start_snr_minus_sinr_p{p}_db": v for p, v in zip((10, 50, 90), pct)})
    return row


def gate_and_archive(current_hashes):
    archive = read_csv(step13.OUT / "summary.csv")
    archive_hashes = {r["path"]: r for r in read_csv(step13.OUT / "sha256.csv")}
    for path, digest in current_hashes.items():
        old = archive_hashes.get(path, {})
        if old.get("before") != digest or old.get("after") != digest:
            raise SystemExit(f"STOP: step13 archive inputs differ: {path}")
    expected = {row["seed"]: row for row in read_csv(step13.BASELINE)}
    gate = []
    for r in archive:
        seed = r["seed"]
        if seed not in ("0", "1", "2", "all_0_2"):
            continue
        ref = expected["all" if seed == "all_0_2" else seed]
        for metric in step13.BASELINE_FIELDS:
            gate.append(dict(seed=seed, metric=metric, step12=ref[metric], step13=r[metric],
                             match=float(ref[metric]) == float(r[metric]), source="archived"))
    write_csv("step12_check.csv", gate)
    if len(gate) != 32 or not all(r["match"] for r in gate):
        raise SystemExit("STOP: archived 1.0 B does not match step12")
    stored = read_csv(step13.OUT / "step12_check.csv")
    recorded = {(r["seed"], r["metric"]): r for r in stored if r["match"] == "True"}
    for r in gate:
        former = recorded.get((r["seed"], r["metric"]), {})
        if former.get("step12") != r["step12"] or former.get("step13") != r["step13"]:
            raise SystemExit("STOP: archived step13 gate disagrees with current comparison")
    print("Step12 archived gate passed 32/32. No 1.0 physics episodes scheduled.", flush=True)
    return archive, read_csv(step13.OUT / "drops_a.csv")


def write_csv(name, rows, fields=None):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        fields = fields or list(dict.fromkeys(k for r in rows for k in r))
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def aggregate(group):
    rows = [ep[0] for ep in group]
    meta = dict(load=rows[0]["load"], direction="B", seed="all_10")
    additive = ("n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "latency_samples",
                "sinr_samples", "latency_cap_samples", "eta_zero_samples", "window_ready_samples",
                "window_low_samples", "window_eligible_steps", "runtime_s")
    row = {**meta, "status": "measured", **{k: sum(r[k] for r in rows) for k in additive}}
    latency = np.concatenate([ep[2] for ep in group])
    row.update(latency_mean_ms=float(latency.mean()),
               latency_p95_ms=float(np.percentile(latency, 95)),
               drop_per_ue_pct=100 * sum(row[f"drop_{k}"] for k in "abc") / row["n_ue"],
               window_low_conn_time_pct=float(np.mean([r["window_low_conn_time_pct"] for r in rows])),
               window_low_eligible_time_pct=sum(
                   r["window_low_eligible_time_pct"] * r["window_eligible_steps"] for r in rows
               ) / row["window_eligible_steps"])
    stats = np.stack([ep[4] for ep in group])
    combined = stats.sum(axis=0)
    combined[:, 5] = stats[:, :, 5].min(axis=0)
    combined[:, 6] = stats[:, :, 6].max(axis=0)
    return (row, np.concatenate([ep[1] for ep in group]),
            [np.concatenate([ep[3][i] for ep in group]) for i in range(2)], combined,
            [r for ep in group for r in ep[6]])


def add_metrics(row, sinr):
    row.update(sinr_summary(sinr),
               latency_cap_pct=100 * row["latency_cap_samples"] / row["latency_samples"],
               eta_zero_pct=100 * row["eta_zero_samples"] / sinr.size)


def variability(rows):
    for load_ratio in (*LOADS, 1.0):
        seed_rows = [r for r in rows if r["load"] == load_ratio]
        for metric in seed_rows[0]:
            if metric in (*SOURCE_FIELDS, "status", "runtime_s"):
                continue
            vals = [r[metric] for r in seed_rows]
            if any(v is None for v in vals):
                continue
            yield dict(load=load_ratio, direction="B", metric=metric, n=len(vals),
                       seed_mean=np.mean(vals), seed_std=np.std(vals, ddof=1),
                       seed_min=min(vals), seed_max=max(vals))


def archive_row(r):
    keys = ("n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "latency_samples")
    seed = int(r["seed"]) if r["seed"].isdigit() else r["seed"]
    return dict(load=1.0, direction="B", seed=seed, status="step13_archive",
                **{k: int(r[k]) for k in keys},
                drop_per_ue_pct=100 * float(r["drop_per_ue"]),
                latency_mean_ms=float(r["latency_mean_ms"]), latency_p95_ms=float(r["latency_p95_ms"]))


def main(issues):
    before = step13.hashes()
    try:
        archive, archive_drops = gate_and_archive(before)
        assert __version__ == "0.2.0" and "> **Bản 0.6.3," in step13.SRS.read_text(encoding="utf-8")
        cfg = load(step13.TRAIN)
        assert cfg.sinr_min_db == -8 and (cfg.rlf_n310, cfg.rlf_n311) == (1, 1)
        assert cfg.design_peak_prb_ratio == 0.75
        grid, eta_h = design_grid(cfg)
        design = [dict(**distribution(dict(load=None, direction=None, seed="median_grid"),
                                       "grid_u_prev_0.75", grid), eta_h=eta_h)]
        seeds, groups, cdfs, radios, drops = [], [], [], [], []
        with (OUT / "weak_samples.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(WEAK_FIELDS)
            # Processes are independent. Each runs one Core episode at a time.
            with ProcessPoolExecutor(max_workers=3) as pool:
                for load_ratio in LOADS:
                    runs = []
                    args = ((cfg, load_ratio, seed) for seed in range(10))
                    for row, sinr, latency, reset, stats, weak, aa, anomalies in pool.map(run_episode, args):
                        meta = {k: row[k] for k in SOURCE_FIELDS}
                        issues.extend(anomalies)
                        writer.writerows((*meta.values(), *(None if np.isnan(v) else v for v in item))
                                         for item in weak)
                        add_metrics(row, sinr)
                        seeds.append(row)
                        runs.append((row, sinr, latency, reset, stats, None, aa))
                        cdfs.extend(cdf(meta, sinr))
                        radios.extend(interference_summary(meta, stats))
                        drops.append(drop_summary(meta, aa))
                        design.extend(distribution(meta, f"reset_u_prev_{u:g}", v)
                                      for u, v in zip((0.0, 0.75), reset))
                    row, sinr, reset, stats, aa = aggregate(runs)
                    meta = {k: row[k] for k in SOURCE_FIELDS}
                    add_metrics(row, sinr)
                    groups.extend([row, dict(load=load_ratio, direction="A", seed="all_10",
                                             status="experiment_flag_unavailable")])
                    cdfs.extend(cdf(meta, sinr))
                    radios.extend(interference_summary(meta, stats))
                    drops.append(drop_summary(meta, aa))
                    design.extend(distribution(meta, f"reset_u_prev_{u:g}", v)
                                  for u, v in zip((0.0, 0.75), reset))
                    print(f"{load_ratio:g} B: 10/10 episodes processed", flush=True)
                    del runs, sinr
        for archived in archive:
            if archived["seed"] == "all_0_2":
                continue
            row = archive_row(archived)
            (groups if row["seed"] == "all_10" else seeds).append(row)
            meta = {k: row[k] for k in SOURCE_FIELDS}
            selected = [d for d in archive_drops
                        if row["seed"] == "all_10" or d["seed"] == str(row["seed"])]
            assert len(selected) == row["drop_a"]
            drops.append(drop_summary(meta, selected))
        groups.append(dict(load=1.0, direction="A", seed="all_10", status="no_archive"))
        write_csv("summary.csv", groups)
        write_csv("seeds.csv", seeds)
        write_csv("seed_variability.csv", list(variability(seeds)))
        write_csv("sinr_cdf.csv", cdfs)
        write_csv("interference.csv", radios)
        write_csv("reset_design.csv", design)
        write_csv("drop_a_metrics.csv", drops)
    finally:
        after = step13.hashes()
        write_csv("sha256.csv", [
            dict(path=path, before=before.get(path), after=after.get(path),
                 match=before.get(path) == after.get(path))
            for path in sorted(before.keys() | after.keys())
        ])
        if before != after:
            raise SystemExit("STOP: protected files changed (see sha256.csv)")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    issues = []
    try:
        main(issues)
    except Exception as exc:
        issues.append(dict(kind=type(exc).__name__, detail=str(exc)))
        raise
    finally:
        write_csv("anomalies.csv", [r for r in issues if r["kind"] not in EXPECTED_RLF],
                  ANOMALY_FIELDS)
        write_csv("rlf_window_notes.csv", [r for r in issues if r["kind"] in EXPECTED_RLF],
                  ANOMALY_FIELDS)
