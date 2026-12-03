"""Run: PYTHONPATH=simulator/src python3.12 -B tests/simulator/integration/diag_step15.py."""

import csv
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

import diag_step13 as step13
import diag_step14 as step14
from energy5g_sim import Core, CoreControl, __version__, load
from energy5g_sim.state import Mode

OUT = step13.OUT.with_name("step15")
SEEDS = range(10)
META = ("policy", "load", "direction", "seed")
DROPS = tuple(f"drop_{kind}" for kind in "abc")
SPLIT = tuple(f"{key}_{phase}" for phase in ("first_control", "later") for key in DROPS)
CTLS = ("forced_ho_drop_b_first_control", "forced_ho_drop_b_later")
WEAK = (
    "step", "ue", "serving", "best", "serving_sinr_db", "best_sinr_db",
    "delta_rsrp_db", "sinr_gain_db", "best_ttt_cnt", "best_sinr_ge_theta",
    "a3_dead_zone_viable", "delta_gt_4db", "delta_gt_4db_ttt_lt_8",
)
ISSUES = (*META, "step", "ue", "kind", "detail")


def policy_mask(cfg, policy):
    assert (cfg.layout_rows, cfg.layout_sites_per_row, cfg.cells_per_site) == (2, 6, 1)
    cells = np.arange(12)
    if policy == "sleep_alt6":
        return (cells // 6 + cells % 6) % 2 == 1
    if policy == "sleep_k3":
        return ~np.isin(cells, (0, 4, 8))
    assert policy == "all_on"
    return np.zeros(12, dtype=bool)


def write_csv(name, rows, fields=None):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class Trace:
    def __init__(self, core, sleep, detailed):
        self.core, self.on, self.detailed = core, ~sleep, detailed
        self.step = 0
        n_steps, n_ue = core._episode_steps, core._ue.serving.size
        self.serving = np.empty((n_steps + 1, n_ue), dtype=np.int16)
        self.serving[0] = core._ue.serving
        self.sinr = np.empty((n_steps, n_ue))
        self.u = np.empty((n_steps, sleep.size))
        self.issues = []
        if detailed:
            self.backlog = np.empty_like(self.sinr)
            self.rsrp = np.empty((n_steps, n_ue, sleep.size))
            self.u_prev = np.empty_like(self.u)
            self.best_ttt = np.empty_like(self.sinr, dtype=np.int16)
            self.users = np.arange(n_ue)

    def flag(self, kind, step=None, ue=None, detail=""):
        self.issues.append(dict(step=step, ue=ue, kind=kind, detail=detail))

    def capture(self, _code, _offset, _value):
        cell, ue = self.core._cell, self.core._ue
        i = self.step
        self.step += 1
        self.serving[self.step], self.sinr[i], self.u[i] = ue.serving, ue.sinr_db, cell.u_ratio
        conn = ue.serving >= 0
        invalid = (conn & (~np.isfinite(ue.sinr_db) | ~np.isfinite(ue.latency_ms)))
        invalid |= ~conn & (~np.isnan(ue.sinr_db) | ~np.isnan(ue.latency_ms))
        for user in np.flatnonzero(invalid):
            self.flag("invalid_ue_sinr_or_latency", self.step, user)
        if not (np.array_equal(cell.mode == Mode.on, self.on)
                and np.isfinite(ue.rsrp_dbm[:, self.on]).all()
                and np.isnan(ue.rsrp_dbm[:, ~self.on]).all()
                and np.isfinite(cell.cpu_pct[self.on]).all()
                and np.isnan(cell.cpu_pct[~self.on]).all()
                and ((0 <= cell.u_ratio) & (cell.u_ratio <= 1)).all()
                and ((0 <= cell.u_prev_ratio) & (cell.u_prev_ratio <= 1)).all()
                and (cell.u_ratio[~self.on] == 0).all()
                and (ue.backlog_bit >= 0).all() and (ue.backlog_bit[~conn] == 0).all()):
            self.flag("invalid_cell_or_backlog_state", self.step)
        if self.detailed:
            self.backlog[i] = ue.backlog_bit
            self.rsrp[i], self.u_prev[i] = ue.rsrp_dbm, cell.u_prev_ratio
            best = ue.rsrp_dbm.argmax(axis=1)
            self.best_ttt[i] = ue.ttt_cnt[self.users, best]


def radio(trace, cfg, ticks):
    """Reconstruct interference for post-connectivity serving using the radio-step u_prev."""
    n_ctl = trace.step // ticks
    track = np.zeros((n_ctl, 4))
    rows = []
    noise = 10 ** ((-174 + 10 * np.log10(cfg.scs_khz * 1000) + cfg.nf_db) / 10)
    for first in range(0, trace.step, 25 * ticks):
        local, user = np.where(trace.serving[first + 1:first + 1 + 25 * ticks] >= 0)
        slot = first + local
        serving = trace.serving[slot + 1, user]
        idx = np.arange(user.size)
        sinr = trace.sinr[slot, user]
        rsrp, util = trace.rsrp[slot, user], trace.u_prev[slot]
        signal = np.power(10.0, rsrp / 10)
        weighted = signal * util
        total = weighted.sum(axis=1)
        serving_i = np.maximum(0, total - weighted[idx, serving])
        serving_calc = 10 * np.log10(signal[idx, serving] / (serving_i + noise))
        np.testing.assert_allclose(serving_calc, sinr, atol=1e-10, rtol=0)
        util_mean = (util.sum(axis=1) - util[idx, serving]) / (util.shape[1] - 1)
        weak = sinr < cfg.sinr_min_db
        valid_power = serving_i > 0
        sec = slot // ticks
        for col, mask, val in (
            (0, valid_power, step14.dbm(serving_i)),
            (1, valid_power, valid_power),
            (2, np.ones_like(weak), util_mean),
            (3, weak, weak),
        ):
            track[:, col] += np.bincount(sec[mask], weights=val[mask], minlength=n_ctl)
        w = np.flatnonzero(weak)
        best = rsrp[w].argmax(axis=1)
        s = serving[w]
        other = best != s
        best_i = np.maximum(0, total[w] - weighted[w, best])
        best_sinr = 10 * np.log10(signal[w, best] / (best_i + noise))
        delta = rsrp[w, best] - rsrp[w, s]
        ttt = trace.best_ttt[slot[w], user[w]]
        viable = other & (best_sinr >= cfg.sinr_min_db)
        dead = viable & (delta > 0) & (delta <= 4)
        high = delta > 4
        waiting = high & (ttt < 8)
        rows.extend(zip(
            slot[w] + 1, user[w], s, best, sinr[w],
            np.where(other, best_sinr, np.nan), delta,
            np.where(other, best_sinr - sinr[w], np.nan),
            np.where(other, ttt, -2), viable, dead, high, waiting,
        ))
    return rows, track


def run_episode(args):
    base_cfg, policy, ratio, seed = args
    cfg = replace(base_cfg, load_profile_ratios=(ratio,))
    detailed = policy == "all_on" and ratio in (0.9, 1.0)
    meta = dict(policy=policy, load=ratio, direction="B", seed=seed)
    sleep = policy_mask(cfg, policy)
    core = Core()
    core.reset(cfg, seed)
    assert (core._cell.mode == Mode.on).all()
    trace = Trace(core, sleep, detailed)
    control = CoreControl(sleep, np.full(sleep.size, cfg.layer_tx_max_dbm[0], dtype=np.float64))
    clock, tool, code = sys.monitoring, 3, Core._physics.__code__
    clock.use_tool_id(tool, "energy5g-step15")
    clock.register_callback(tool, clock.events.PY_RETURN, trace.capture)
    clock.set_local_events(tool, code, clock.events.PY_RETURN)
    ticks = core._steps_per_control
    assert ticks == 25 and core._episode_steps % ticks == 0
    n_ctl = core._episode_steps // ticks
    drops_per_ctl = np.zeros(n_ctl, dtype=int)
    seen, dropped_ues = set(), set()
    counts = Counter()
    forced_attempts = 0
    try:
        for i in range(n_ctl):
            result = core.step(control)
            assert trace.step == (i + 1) * ticks and not result.terminated
            assert result.truncated == (i + 1 == n_ctl)
            phase = "first_control" if i == 0 else "later"
            failed = [e for e in result.events if e["ev"] == "handover" and not e["ok"]]
            forced_attempts += sum(e["ev"] == "handover" and e["forced"] for e in result.events)
            by_kind = Counter()
            for e in result.events:
                if e["ev"] != "drop":
                    continue
                key = (e["step"], e["ue"])
                if key in seen or (e["step"] - 1) // ticks != i:
                    trace.flag("duplicate_or_misplaced_drop", *key)
                seen.add(key)
                dropped_ues.add(e["ue"])
                by_kind[f"drop_{e['kind']}"] += 1
            for key in DROPS:
                counts[key] += by_kind[key]
                counts[f"{key}_{phase}"] += by_kind[key]
                if by_kind[key] != getattr(result.kpi, key):
                    trace.flag("control_events_vs_kpi", trace.step, detail=key)
            counts[f"forced_ho_drop_b_{phase}"] += sum(e["forced"] for e in failed)
            if len(failed) != by_kind["drop_b"] or len(failed) != result.kpi.ho_fail:
                trace.flag("failed_ho_vs_drop_b", trace.step)
            drops_per_ctl[i] = sum(by_kind.values())
    finally:
        clock.set_local_events(tool, code, 0)
        clock.register_callback(tool, clock.events.PY_RETURN, None)
        clock.free_tool_id(tool)

    end = next(e for e in result.events if e["ev"] == "episode_end")
    for key in DROPS:
        if end[key] != counts[key]:
            trace.flag("episode_events_vs_kpi", trace.step, detail=key)
    slots, users = np.where((trace.serving[:-1] >= 0) & (trace.serving[1:] < 0))
    transitions = set(zip(slots + 1, users))
    for step, user in seen ^ transitions:
        trace.flag("drop_events_vs_serving_transition", step, user, str((step, user) in seen))
    latency = np.concatenate(core._episode_kpi._latency_samples)
    conn = trace.serving[1:] >= 0
    values = trace.sinr[conn]
    assert len(values) == len(latency) and np.isfinite(values).all()
    assert float(latency.mean()) == end["latency_mean_ms"]
    assert float(np.percentile(latency, 95)) == end["latency_p95_ms"]
    assert cfg.se_snr_min_db == -10 and cfg.se_alpha > 0 and cfg.latency_cap_ms == 500
    row = {
        **meta, "n_ue": end["n_ue"], **{key: counts[key] for key in (*DROPS, *SPLIT, *CTLS)},
        "ue_with_drop": len(dropped_ues), "forced_ho_attempts": forced_attempts,
        **{key: end[key] for key in ("latency_mean_ms", "latency_p95_ms",
                                       "power_mean_w", "energy_kwh", "n_cpu_over", "n_prb_over")},
        "latency_samples": len(latency), "latency_cap_samples": int(np.sum(latency == 500)),
        "eta_zero_samples": int(np.sum(values < cfg.se_snr_min_db)),
    }
    pack = dict(row=row, sinr=values, latency=latency, u=trace.u, on=~sleep,
                issues=[{**meta, **e} for e in trace.issues])
    if detailed:
        weak, track = radio(trace, cfg, ticks)
        counts_per_ctl = conn.reshape(n_ctl, ticks, conn.shape[1]).sum(axis=(1, 2))
        assert len(weak) == int(np.sum(values < -8)) == int(track[:, 3].sum())
        assert int(counts_per_ctl.sum()) == len(values)
        sec_u = trace.u.reshape(n_ctl, ticks, -1).mean(axis=(1, 2))
        time = np.column_stack((sec_u, track, counts_per_ctl, drops_per_ctl))
        pack.update(weak=weak, time=time, backlog=trace.backlog)
    print(f"{policy} {ratio:g} seed {seed}: " + "/".join(str(row[k]) for k in DROPS), flush=True)
    return pack


def meta_for(row):
    return {k: row[k] for k in META}


def percentages(row, sinr, prb):
    row.update(step14.sinr_summary(sinr), u_on_mean=float(prb.mean()))
    n = row["n_ue"]
    row["drop_per_ue"] = sum(row[k] for k in DROPS) / n
    row["drop_per_ue_pct"] = 100 * row["drop_per_ue"]
    row["drop_per_ue_excluding_first_pct"] = 100 * sum(row[f"{k}_later"] for k in DROPS) / n
    row["latency_cap_pct"] = 100 * row["latency_cap_samples"] / len(sinr)
    row["eta_zero_pct"] = 100 * row["eta_zero_samples"] / len(sinr)


def saturation_runs(values, boundary):
    padded = np.r_[False, values >= boundary, False]
    edges = np.flatnonzero(padded[1:] != padded[:-1])
    return int(np.count_nonzero(edges[1::2] - edges[::2] >= 25))


def prb_row(meta, arrays, cell=None):
    samples = np.concatenate([x.ravel() for x in arrays])
    runs = [col for arr in arrays for col in (arr.T if arr.ndim == 2 else [arr])]
    return dict(**meta, cell=cell, samples=len(samples), u_mean=samples.mean(),
                u_p10=np.percentile(samples, 10), u_p50=np.percentile(samples, 50),
                u_p90=np.percentile(samples, 90), u_ge_099_pct=100 * np.mean(samples >= 0.99),
                saturated_runs_ge_25=sum(saturation_runs(x, 1.0) for x in runs),
                saturated_runs_ge_25_tol_1e12=sum(saturation_runs(x, 1 - 1e-12) for x in runs))


def backlog_summary(backlogs, row):
    values = np.concatenate(backlogs, axis=0)
    total = values.sum(axis=1)
    row.update(backlog_total_mean_bit=total.mean(), backlog_total_p95_bit=np.percentile(total, 95),
               backlog_ue_mean_bit=values.mean(), backlog_ue_p95_bit=np.percentile(values, 95),
               backlog_positive_pct=100 * np.mean(values > 0),
               backlog_gt_1bit_pct=100 * np.mean(values > 1))
    meta = meta_for(row)
    p95 = np.percentile(values, 95, axis=0)
    return [dict(**meta, ue=i, mean_bit=mean, p95_bit=p95[i], pct_positive=pct)
            for i, (mean, pct) in enumerate(zip(
                values.mean(axis=0), 100 * (values > 0).mean(axis=0),
            ))]


def summarize_weak(meta, rows):
    n = len(rows)
    cols = np.asarray(rows)
    gain = cols[:, 7]
    gain = gain[np.isfinite(gain)]
    high = int(cols[:, 11].sum())
    wait = int(cols[:, 12].sum())
    return dict(**meta, weak_samples=n, best_differs_samples=len(gain),
                best_sinr_ge_theta_pct=100 * cols[:, 9].mean(),
                viable_a3_dead_zone_pct=100 * cols[:, 10].mean(),
                delta_gt_4db_pct=100 * high / n, delta_gt_4db_ttt_lt_8_pct=100 * wait / n,
                ttt_lt_8_given_delta_gt_4db_pct=100 * wait / high if high else None,
                sinr_gain_mean_db=gain.mean(),
                **{f"sinr_gain_p{p}_db": v for p, v in zip(step14.PCTS, np.percentile(gain, step14.PCTS))},
                **{f"delta_rsrp_p{p}_db": v for p, v in zip(step14.PCTS, np.percentile(cols[:, 6], step14.PCTS))})


def timeseries(meta, tracks):
    table = np.stack(tracks)
    for i, values in enumerate(table.transpose(1, 0, 2), 1):
        u, power, power_n, _, weak, connected, drops = values.T
        valid = power_n > 0
        yield dict(**meta, second=i, u_mean=u.mean(),
                   interference_mean_dbm=np.mean(power[valid] / power_n[valid]) if valid.any() else None,
                   sinr_lt_m8_pct=100 * np.mean(weak / connected), drops_mean=drops.mean(),
                   drops_total=int(drops.sum()))


def combined(group):
    rows = [pack["row"] for pack in group]
    meta = {**meta_for(rows[0]), "seed": "all_10"}
    additive = ("n_ue", *DROPS, *SPLIT, *CTLS, "ue_with_drop", "forced_ho_attempts",
                "latency_samples", "latency_cap_samples", "eta_zero_samples", "n_cpu_over", "n_prb_over")
    latency = np.concatenate([pack["latency"] for pack in group])
    return dict(**meta, **{k: sum(r[k] for r in rows) for k in additive},
                latency_mean_ms=float(latency.mean()),
                latency_p95_ms=float(np.percentile(latency, 95)),
                power_mean_w=float(np.mean([r["power_mean_w"] for r in rows])),
                energy_kwh=float(np.mean([r["energy_kwh"] for r in rows])))


def check(row, ref, label, metrics, checks):
    for metric in metrics:
        actual, expected = row[metric], float(ref[metric])
        checks.append(dict(reference=label, load=row["load"], seed=row["seed"],
                           metric=metric, expected=expected, actual=actual, match=actual == expected))
    if not all(r["match"] for r in checks):
        raise SystemExit(f"STOP: {label} differs at seed {row['seed']} (baseline_check.csv)")


def archived_rows(path):
    return {r["seed"]: r for r in step14.read_csv(path)}


def save_group(group, outputs, weak_writer, baselines):
    pooled = combined(group)
    for pack in [*group, dict(row=pooled)]:
        row = pack["row"]
        runs = group if row is pooled else [pack]
        meta = meta_for(row)
        on = runs[0]["on"]
        sinr = runs[0]["sinr"] if len(runs) == 1 else np.concatenate([r["sinr"] for r in runs])
        prbs = [r["u"][:, on] for r in runs]
        percentages(row, sinr, np.concatenate(prbs))
        if "time" in runs[0]:
            tracks = [r["time"] for r in runs]
            sums = np.sum(tracks, axis=(0, 1))
            row.update(interference_mean_dbm=sums[1] / sums[2],
                       u_prev_other_cells_mean=sums[3] / sums[5])
            weak = [item for r in runs for item in r["weak"]]
            outputs["weak_summary"].append(summarize_weak(meta, weak))
            outputs["cdf"].extend(step14.cdf(meta, sinr))
            outputs["prb"].append(prb_row(meta, prbs))
            for cell in range(len(on)):
                outputs["prb"].append(prb_row(meta, [r["u"][:, cell] for r in runs], cell))
            outputs["backlog"].extend(backlog_summary([r["backlog"] for r in runs], row))
            if row is pooled:
                outputs["time"].extend(timeseries(meta, tracks))
            else:
                weak_writer.writerows((*meta.values(), *(
                    None if np.isnan(v) or (idx == 8 and v == -2) else v
                    for idx, v in enumerate(item)
                )) for item in weak)
        if row["policy"] != "all_on":
            paired = [baselines[row["load"], r["row"]["seed"]] for r in runs]
            savings = [100 * (1 - r["row"]["energy_kwh"] / base) for r, base in zip(runs, paired)]
            row["all_on_pair_mean_energy_kwh"] = float(np.mean(paired))
            row["energy_saving_pct"] = float(np.mean(savings))
        outputs["summary" if row is pooled else "seeds"].append(row)


def main(issues, checks):
    cfg = load(step13.TRAIN)
    assert __version__ == "0.2.0"
    assert "> **Bản 0.6.3," in step13.SRS.read_text(encoding="utf-8")
    assert cfg.sinr_min_db == -8 and cfg.ho_a3_offset_db + cfg.ho_hysteresis_db == 4
    assert round(cfg.ho_ttt_ms / (cfg.physics_step_s * 1000)) == 8
    step12 = archived_rows(step13.BASELINE)
    old13 = archived_rows(step13.OUT / "summary.csv")
    old14 = {(float(r["load"]), int(r["seed"])): r for r in step14.read_csv(step14.OUT / "seeds.csv")
             if r["load"] in ("0.2", "0.5") and r["direction"] == "B"}
    assert len(old14) == 20
    baselines = {}
    energy_archived = all(r.get("energy_kwh") for r in old14.values())
    if energy_archived:
        baselines.update({key: float(r["energy_kwh"]) for key, r in old14.items()})
    else:
        print("Step14 energy missing: replaying 20 paired all_on baseline episodes after gate.", flush=True)
    outputs = {key: [] for key in ("summary", "seeds", "weak_summary", "prb", "backlog", "cdf", "time")}
    with ProcessPoolExecutor(max_workers=4) as pool, (
        OUT / "weak_samples.csv"
    ).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow((*META, *WEAK))
        first = list(pool.map(run_episode, [(cfg, "all_on", 1.0, seed) for seed in range(3)]))
        for pack in first:
            row = pack["row"]
            row["drop_per_ue"] = sum(row[k] for k in DROPS) / row["n_ue"]
            issues.extend(pack["issues"])
            check(row, step12[str(row["seed"])], "step12", step13.BASELINE_FIELDS, checks)
        refs = [p["row"] for p in first]
        total = sum(r["latency_samples"] for r in refs)
        gate = combined(first)
        gate.update(seed="all_0_2", drop_per_ue=sum(gate[k] for k in DROPS) / gate["n_ue"],
                    latency_mean_ms=sum(r["latency_mean_ms"] * r["latency_samples"] for r in refs) / total)
        check(gate, step12["all"], "step12", step13.BASELINE_FIELDS, checks)
        print("Live step12 gate passed: 32/32 exact comparisons.", flush=True)
        write_csv("baseline_check.csv", checks)
        anchor_metrics = (*step13.BASELINE_FIELDS, "latency_p95_ms")
        for pack in first:
            check(pack["row"], old13[str(pack["row"]["seed"])], "step13", anchor_metrics, checks)

        jobs = [("all_on", 1.0), ("all_on", 0.9)]
        if not energy_archived:
            jobs.extend(("all_on", ratio) for ratio in (0.2, 0.5))
        jobs.extend((policy, ratio) for policy in ("sleep_alt6", "sleep_k3") for ratio in (0.2, 0.5))
        for policy, ratio in jobs:
            gated = policy == "all_on" and ratio == 1.0
            group = first if gated else []
            for pack in pool.map(run_episode, ((cfg, policy, ratio, s) for s in (range(3, 10) if gated else SEEDS))):
                row = pack["row"]
                issues.extend(pack["issues"])
                if gated:
                    row["drop_per_ue"] = sum(row[k] for k in DROPS) / row["n_ue"]
                    check(row, old13[str(row["seed"])], "step13", anchor_metrics, checks)
                elif policy == "all_on" and ratio in (0.2, 0.5):
                    row["drop_per_ue_pct"] = 100 * sum(row[k] for k in DROPS) / row["n_ue"]
                    check(row, old14[ratio, row["seed"]], "step14", (
                        *DROPS, "ue_with_drop", "drop_per_ue_pct", "latency_mean_ms",
                        "latency_p95_ms", "latency_samples", "latency_cap_samples", "eta_zero_samples",
                    ), checks)
                    baselines[ratio, row["seed"]] = row["energy_kwh"]
                group.append(pack)
            save_group(group, outputs, writer, baselines)
            if gated:
                pooled = outputs["summary"][-1]
                actual = {**pooled, "latency_mean_ms": sum(
                    p["row"]["latency_mean_ms"] * p["row"]["latency_samples"] for p in group
                ) / pooled["latency_samples"]}
                check(actual, old13["all_10"], "step13", anchor_metrics, checks)
                first.clear()
            print(f"{policy} {ratio:g}: 10/10 complete", flush=True)
            del group
    for key, rows in outputs.items():
        fields = list(dict.fromkeys(k for r in rows for k in r))
        write_csv(f"{key}.csv", rows, fields)
    write_csv("energy_baselines.csv", [
        dict(load=ratio, seed=seed, energy_kwh=energy,
             source="step14" if energy_archived else "step15_replay")
        for (ratio, seed), energy in baselines.items()
    ])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    before = step13.hashes()
    issues, checks = [], []
    try:
        assert saturation_runs(np.r_[np.ones(25), 0, np.ones(24)], 1) == 1
        main(issues, checks)
    except Exception as exc:
        issues.append(dict(kind=type(exc).__name__, detail=str(exc)))
        raise
    finally:
        write_csv("anomalies.csv", issues, ISSUES)
        if checks:
            write_csv("baseline_check.csv", checks)
        after = step13.hashes()
        write_csv("sha256.csv", [
            dict(path=path, before=before.get(path), after=after.get(path),
                 match=before.get(path) == after.get(path))
            for path in sorted(before.keys() | after.keys())
        ])
        if before != after:
            raise SystemExit("STOP: protected files changed (see sha256.csv)")
