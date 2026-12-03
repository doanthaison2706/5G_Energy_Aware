"""Run: PYTHONPATH=simulator/src python3.12 -B tests/simulator/integration/diag_step17.py."""

import hashlib
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

import diag_step13 as step13
import diag_step14 as step14
import diag_step15 as step15
import diag_step16 as step16
from energy5g_sim import Core, CoreControl, __version__, load
from energy5g_sim.engine.design import design_rate
from energy5g_sim.state import Mode

OUT = step13.OUT.with_name("step17")
LOADS = (0.5, 0.8, 0.9, 1.0)
CONDITIONS = step16.CONDITIONS
CELL_GROUPS = {
    "middle_6": (2, 3, 4, 8, 9, 10),
    "x30_2": (1, 7),
    "outer_4": (0, 5, 6, 11),
}
RADIO_CASES = ("actual_B", "static_075", "static_100")
SUMS = (
    "samples", "eta", "eta_zero", "inv_positive_eta", "n_prb", "fresh_n_prb", "backlog",
    "backlog_positive", "positive_I", "I_dbm", "near_10db_abs", "near_10db_or_higher",
    "top1_share", "top2_share", "I_mw", "top1_mw", "top2_mw",
)


def manifest():
    before = step16.manifest()
    for path in sorted(step16.OUT.rglob("*")):
        if path.is_file():
            before[str(path.relative_to(step13.ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return before


def write_csv(name, rows, fields=None):
    with (OUT / name).open("w", encoding="utf-8", newline="") as file:
        writer = step16.csv.DictWriter(file, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class Observer:
    def __init__(self, core, expected_demand, capture_events):
        self.core = core
        self.step = 0
        self.expected_demand = expected_demand
        self.capture_events = capture_events
        ue, cell = core._ue, core._cell
        steps, (users, cells) = core._episode_steps, ue.rsrp_dbm.shape
        self.rsrp = np.empty((steps, users, cells))
        self.u_prev = np.empty((steps, cells))
        self.u = np.empty_like(self.u_prev)
        self.D = np.empty_like(self.u)
        self.serving = np.empty((steps, users), dtype=np.int16)
        self.eta = np.empty((steps, users))
        self.backlog = np.empty_like(self.eta)
        self.request = np.empty_like(self.eta)
        self.sinr = np.empty_like(self.eta)
        self.prev_t310 = ue.t310_step
        self.position = {}
        self.drop_b_state = {}

    def physics(self, _code, _offset, value):
        state = sys._getframe(1).f_locals
        ue, cell = self.core._ue, self.core._cell
        s = self.step
        self.step += 1
        assert state["step"] == self.step
        conn = ue.serving >= 0
        assert (cell.mode == Mode.on).all()
        assert np.all(ue.demand_bps[conn] == self.expected_demand)
        assert np.all(ue.demand_bps[~conn] == 0)
        n_prb = state["allocation"].n_prb
        self.rsrp[s], self.u_prev[s], self.u[s] = ue.rsrp_dbm, cell.u_prev_ratio, cell.u_ratio
        self.serving[s], self.eta[s], self.backlog[s] = ue.serving, state["eta"], ue.backlog_bit
        self.request[s], self.sinr[s] = n_prb, ue.sinr_db
        self.D[s] = np.bincount(ue.serving[conn], n_prb[conn], minlength=len(cell.mode)) / self.core._cfg.n_rb
        for e in value[0]:
            if e["ev"] == "drop" and e["kind"] == "b":
                u = e["ue"]
                self.drop_b_state[self.step, u] = int(self.prev_t310[u])
            if self.capture_events and (e["ev"] == "drop" and e["kind"] == "a"
                                        or e["ev"] == "rlf" and e["phase"] == "start"):
                self.position[self.step, e["ue"]] = tuple(ue.pos_m[e["ue"], :2])
        self.prev_t310 = ue.t310_step


def extract(obs, cfg):
    """Static calculations on recorded arrays after Core finishes the episode."""
    n_cell = obs.u.shape[1]
    sums = np.zeros((len(SUMS), n_cell))
    max_backlog = np.zeros(n_cell)
    n_samples = int(np.count_nonzero(obs.serving >= 0))
    sinr = np.empty((3, n_samples))
    start = 0
    max_error = 0.0
    noise = 10 ** ((-174 + 10 * np.log10(cfg.scs_khz * 1000) + cfg.nf_db) / 10)
    rb_bw = 12 * cfg.scs_khz * 1000
    for first in range(0, obs.step, 500):
        local, user = np.where(obs.serving[first:first + 500] >= 0)
        slot = first + local
        serving = obs.serving[slot, user]
        idx = np.arange(len(serving))
        raw = np.power(10.0, obs.rsrp[slot, user] / 10)
        signal = raw[idx, serving].copy()
        weighted = raw * obs.u_prev[slot]
        actual_I = np.maximum(0, weighted.sum(axis=1) - weighted[idx, serving])
        raw[idx, serving] = 0
        full_I = raw.sum(axis=1)
        static = 10 * np.log10(signal / (np.array((actual_I, 0.75 * full_I, full_I)) + noise))
        max_error = max(max_error, float(abs(static[0] - obs.sinr[slot, user]).max()))
        sinr[:, start:start + len(serving)] = static
        start += len(serving)

        weighted[idx, serving] = 0
        top2 = np.partition(weighted, -2, axis=1)[:, -2:]
        top1_mw = top2[:, 1]
        top2_mw = top2.sum(axis=1)
        I_positive = actual_I > 0
        top1_share = np.divide(top1_mw, actual_I, out=np.zeros_like(signal), where=I_positive)
        top2_share = np.divide(top2_mw, actual_I, out=np.zeros_like(signal), where=I_positive)
        i_dbm = 10 * np.log10(actual_I, out=np.zeros_like(signal), where=I_positive)
        near = weighted >= signal[:, None] / 10
        near_abs = np.count_nonzero(near & (weighted <= 10 * signal[:, None]), axis=1)
        near_high = np.count_nonzero(near, axis=1)

        eta, backlog = obs.eta[slot, user], obs.backlog[slot, user]
        reciprocal = np.divide(1, eta, out=np.zeros_like(eta), where=eta > 0)
        n_prb = obs.request[slot, user]
        vals = (
            np.ones_like(signal), eta, eta == 0, reciprocal, n_prb,
            obs.expected_demand / rb_bw * reciprocal, backlog, backlog > 0,
            I_positive, i_dbm, near_abs, near_high, top1_share, top2_share,
            actual_I, top1_mw, top2_mw,
        )
        for dst, value in zip(sums, vals, strict=True):
            dst += np.bincount(serving, value, minlength=n_cell)
        np.maximum.at(max_backlog, serving, backlog)

    assert n_samples == start and sums[0].sum() == n_samples and max_error < 1e-10
    assert np.array_equal(np.isnan(obs.sinr), obs.serving < 0)
    np.testing.assert_allclose(obs.u, np.minimum(1, obs.D), atol=1e-12, rtol=0)
    assert np.isfinite(sinr).all() and np.isfinite(sums).all()
    return sums, max_backlog, sinr, max_error


def event_details(meta, obs, events, cell_pos):
    windows = step16.close_windows(events, obs.step)
    closes_b = {(end, user) for user, _, end, outcome, _ in windows if outcome == "drop_b"}
    misses = []
    for e in events:
        if e["ev"] != "drop" or e["kind"] != "b":
            continue
        key = (e["step"], e["ue"])
        same_step_stop = any(r["ev"] == "rlf" and r.get("phase") == "stop"
                             and (r["step"], r["ue"]) == key for r in events)
        misses.append(dict(**meta, step=e["step"], ue=e["ue"], serving=e["cell"],
                           prior_t310_cnt=obs.drop_b_state[key], rlf_stop_same_step=same_step_stop,
                           closes_t310_window=key in closes_b))
    pairs = []
    if meta["load"] == 1.0:
        for ue, start, end, outcome, _ in windows:
            if outcome != "drop_a":
                continue
            s = int(obs.serving[start - 1, ue])
            b = int(obs.rsrp[start - 1, ue].argmax())
            assert s >= 0 and s != b
            cell1, cell2 = cell_pos[s], cell_pos[b]
            normal = cell2 - cell1
            mid = (cell1 + cell2) / 2
            x, y = obs.position[start, ue]
            x_end, y_end = obs.position[end, ue]
            distance = abs(np.dot(np.array([x, y]) - mid, normal)) / np.linalg.norm(normal)
            distance_end = abs(np.dot(np.array([x_end, y_end]) - mid, normal)) / np.linalg.norm(normal)
            pairs.append(dict(**meta, ue=ue, t310_start=start, t310_end=end, serving=s,
                              best_cell_at_start=b, x_m=x, y_m=y, serving_x_m=cell1[0],
                              serving_y_m=cell1[1], best_x_m=cell2[0], best_y_m=cell2[1],
                              bisector_distance_m=distance, within_3m=distance <= 3,
                              expiry_x_m=x_end, expiry_y_m=y_end,
                              expiry_bisector_distance_m=distance_end, expiry_within_3m=distance_end <= 3))
    return misses, pairs


def run_episode(args):
    cfg, ratio, seed = args
    cfg = replace(cfg, load_profile_ratios=(ratio,))
    meta = dict(**CONDITIONS, load=ratio, seed=seed)
    core = Core()
    core.reset(cfg, seed)
    eta_h, r_design = design_rate(cfg, core._channel)
    demand = r_design * cfg.traffic_scale * ratio
    assert core._demand_bps == demand
    obs = Observer(core, demand, ratio == 1.0)
    size = len(core._cell.mode)
    ctl = CoreControl(np.zeros(size, dtype=bool),
                      np.full(size, cfg.layer_tx_max_dbm[0], dtype=np.float64))
    mon, code, tool = sys.monitoring, Core._physics.__code__, 3
    mon.use_tool_id(tool, "energy5g-step17")
    mon.register_callback(tool, mon.events.PY_RETURN, obs.physics)
    mon.set_local_events(tool, code, mon.events.PY_RETURN)
    events = []
    try:
        while True:
            result = core.step(ctl)
            events.extend(result.events)
            if result.truncated:
                break
            assert not result.terminated
    finally:
        mon.set_local_events(tool, code, 0)
        mon.register_callback(tool, mon.events.PY_RETURN, None)
        mon.free_tool_id(tool)
    assert obs.step == core._episode_steps
    end = next(e for e in result.events if e["ev"] == "episode_end")
    drops = [e for e in events if e["ev"] == "drop"]
    counts = Counter(e["kind"] for e in drops)
    assert all(counts[k] == end[f"drop_{k}"] for k in "abc")
    assert np.isfinite(obs.D).all() and np.isfinite(obs.backlog).all()
    sums, max_backlog, sinr, err = extract(obs, cfg)
    misses, pairs = event_details(meta, obs, events, core._cell.pos_m[:, :2])
    kpi = dict(**meta, n_ue=end["n_ue"], ue_with_drop=len({e["ue"] for e in drops}),
               latency_mean_ms=end["latency_mean_ms"], latency_p95_ms=end["latency_p95_ms"],
               latency_samples=sinr.shape[1], **{f"drop_{k}": counts[k] for k in "abc"})
    design = dict(**meta, eta_h_design=eta_h, n_prb_per_ue_design=(
        cfg.design_peak_prb_ratio * cfg.n_rb / cfg.design_ue_per_trxp),
        r_design_bps=r_design, traffic_scale=cfg.traffic_scale,
        ru_formula_bps=demand, ru_core_bps=core._demand_bps, ru_exact=core._demand_bps == demand)
    print(f"{ratio:g} seed {seed}: {sinr.shape[1]} samples, a/b={counts['a']}/{counts['b']}",
          flush=True)
    return kpi, design, obs.D, obs.u, sums, max_backlog, sinr, err, misses, pairs


def ab_tables(meta, D, u, sums, backlog_max, positions):
    for name, cells in [(str(i), (i,)) for i in range(12)] + list(CELL_GROUPS.items()) + [
        ("all_cells", tuple(range(12))),
    ]:
        demand, allocation = D[:, cells], u[:, cells]
        stats = dict(zip(SUMS, sums[:, cells].sum(axis=1), strict=True))
        sample = stats["samples"]
        positive = stats["positive_I"]
        zero_eta = stats["eta_zero"]
        info = dict(**meta, group=name, members=" ".join(map(str, cells)),
                    cell_step_samples=demand.size, ue_step_samples=int(sample),
                    x_m=positions[cells[0], 0] if len(cells) == 1 else None,
                    y_m=positions[cells[0], 1] if len(cells) == 1 else None)
        yield (
            dict(**info, demand_prb_ratio_mean=demand.mean(), demand_prb_ratio_p90=np.percentile(demand, 90),
                 demand_gt_1_pct=100 * np.mean(demand > 1), allocation_prb_ratio_mean=allocation.mean(),
                 allocation_ge_099_pct=100 * np.mean(allocation >= 0.99),
                 eta_arithmetic_mean=stats["eta"] / sample, eta_zero_pct=100 * zero_eta / sample,
                 eta_harmonic_mean=0 if zero_eta else sample / stats["inv_positive_eta"],
                 eta_harmonic_positive_only=(sample - zero_eta) / stats["inv_positive_eta"],
                 n_prb_mean_per_ue=stats["n_prb"] / sample,
                 fresh_n_prb_mean_per_ue=stats["fresh_n_prb"] / sample,
                 backlog_positive_pct=100 * stats["backlog_positive"] / sample,
                 backlog_mean_bit=stats["backlog"] / sample,
                 backlog_max_bit=backlog_max[list(cells)].max()),
            dict(**info, positive_I_samples=int(positive), interference_mean_dbm=stats["I_dbm"] / positive,
                 near_10db_abs_mean=stats["near_10db_abs"] / sample,
                 near_10db_or_higher_mean=stats["near_10db_or_higher"] / sample,
                 top1_mean_share_pct=100 * stats["top1_share"] / positive,
                 top2_mean_share_pct=100 * stats["top2_share"] / positive,
                 top1_linear_sum_share_pct=100 * stats["top1_mw"] / stats["I_mw"],
                 top2_linear_sum_share_pct=100 * stats["top2_mw"] / stats["I_mw"]),
        )


def offline_table(meta, sinr, max_error):
    for case, values in zip(RADIO_CASES, sinr, strict=True):
        p10, p50, p90 = np.percentile(values, (10, 50, 90))
        yield dict(**meta, radio_case=case, samples=len(values), sinr_p10_db=p10, sinr_p50_db=p50,
                   sinr_p90_db=p90, sinr_lt_theta_pct=100 * np.mean(values < CONDITIONS["theta_db"]),
                   actual_vs_core_max_abs_error_db=max_error if case == "actual_B" else None)


def group_pairs(rows):
    counts = Counter((r["serving"], r["best_cell_at_start"]) for r in rows)
    for pair, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        chosen = [r for r in rows if (r["serving"], r["best_cell_at_start"]) == pair]
        yield pair_stats(chosen, pair, count)
    yield pair_stats(rows, ("all", "all"), len(rows))


def pair_stats(rows, pair, count):
    close = sum(r["within_3m"] for r in rows)
    close_expiry = sum(r["expiry_within_3m"] for r in rows)
    return dict(**CONDITIONS, load=1.0, seed="all_10", serving=pair[0], best_cell_at_start=pair[1],
                events=count, within_3m=close, within_3m_pct=100 * close / count,
                bisector_distance_median_m=np.median([r["bisector_distance_m"] for r in rows]),
                expiry_within_3m=close_expiry, expiry_within_3m_pct=100 * close_expiry / count)


def compare_previous(pairs, b_rows):
    w13 = step14.read_csv(step13.OUT / "drops_a.csv")
    previous = {(int(r["seed"]), int(r["ue"]), int(r["step"])): r for r in w13}
    assert len(pairs) == len(previous) == 264
    for r in pairs:
        old = previous[r["seed"], r["ue"], r["t310_end"]]
        assert (r["t310_start"], r["serving"], r["best_cell_at_start"]) == tuple(
            int(old[k]) for k in ("t310_start_step", "serving", "start_best_cell"))
        assert (r["x_m"], r["y_m"], r["expiry_x_m"], r["expiry_y_m"]) == tuple(
            float(old[k]) for k in ("start_x_m", "start_y_m", "expiry_x_m", "expiry_y_m"))
    prior = {(float(r["load"]), r["seed"]): int(r["drop_b"]) for r in step14.read_csv(
        step16.OUT / "cohorts.csv")}
    table = []
    for ratio in (0.9, 1.0):
        for seed in (*range(10), "all_10"):
            rows = [r for r in b_rows if r["load"] == ratio and (seed == "all_10" or r["seed"] == seed)]
            cohort_n = sum(r["closes_t310_window"] for r in rows)
            ref_n = (sum(prior[ratio, str(s)] for s in range(10)) if seed == "all_10"
                     else prior[ratio, str(seed)])
            assert cohort_n == ref_n
            table.append(dict(**CONDITIONS, load=ratio, seed=seed, drop_b_episode=len(rows),
                              drop_b_t310_window_end=cohort_n, drop_b_step16_cohort=ref_n,
                              outside_cohort=len(rows) - cohort_n))
    return table


def main(checks):
    cfg = load(step13.TRAIN)
    assert __version__ == "0.2.0" and cfg.sinr_min_db == -8
    assert "> **Bản 0.6.3," in step13.SRS.read_text(encoding="utf-8")
    from energy5g_sim.propagation.fields import place_cells

    positions = place_cells(cfg)
    old = {}
    for folder in (step14.OUT, step15.OUT):
        for row in step14.read_csv(folder / "seeds.csv"):
            ratio = float(row["load"])
            if ratio not in LOADS or (folder == step15.OUT and (
                row["policy"] != "all_on" or ratio not in (0.9, 1.0)
            )):
                continue
            old[ratio, int(row["seed"])] = row
    out_a, out_b, radio, design, missing, pairs = [], [], [], [], [], []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for ratio in LOADS:
            packs = []
            for pack in pool.map(run_episode, ((cfg, ratio, seed) for seed in range(10))):
                kpi, rate, D, u, sums, backlog, sinr, err, b_events, aa = pack
                ref = old[ratio, kpi["seed"]]
                step15.check(kpi, ref, "step14" if ratio <= 0.8 else "step15",
                             ("n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "latency_samples",
                              "latency_mean_ms", "latency_p95_ms"), checks)
                actual = tuple(offline_table({**CONDITIONS, "load": ratio, "seed": kpi["seed"]}, sinr, err))
                for metric in ("sinr_p10_db", "sinr_p50_db", "sinr_p90_db"):
                    assert abs(float(ref[metric]) - actual[0][metric]) <= 1e-10
                radio.extend(actual)
                design.append(rate)
                if ratio >= 0.9:
                    missing.extend(b_events)
                pairs.extend(aa)
                packs.append(pack)
            physical = np.concatenate([p[2] for p in packs])
            used = np.concatenate([p[3] for p in packs])
            stats = np.sum([p[4] for p in packs], axis=0)
            maxima = np.max([p[5] for p in packs], axis=0)
            meta = dict(**CONDITIONS, load=ratio, seed="all_10")
            for p in packs:
                seed_meta = {**meta, "seed": p[0]["seed"]}
                for a, b in ab_tables(seed_meta, p[2], p[3], p[4], p[5], positions):
                    out_a.append(a)
                    out_b.append(b)
            for a, b in ab_tables(meta, physical, used, stats, maxima, positions):
                out_a.append(a)
                out_b.append(b)
            for index, case in enumerate(RADIO_CASES):
                data = np.concatenate([p[6][index] for p in packs])
                p10, p50, p90 = np.percentile(data, (10, 50, 90))
                radio.append(dict(**meta, radio_case=case, samples=len(data), sinr_p10_db=p10,
                                  sinr_p50_db=p50, sinr_p90_db=p90,
                                  sinr_lt_theta_pct=100 * np.mean(data < cfg.sinr_min_db),
                                  actual_vs_core_max_abs_error_db=max(p[7] for p in packs)
                                  if index == 0 else None))
            print(f"{ratio:g}: 10/10 complete", flush=True)
            del packs
    reconcile = compare_previous(pairs, missing)
    write_csv("prb_eta_backlog.csv", out_a)
    write_csv("interference.csv", out_b)
    write_csv("offline_sinr.csv", radio)
    write_csv("design_and_demand.csv", design)
    write_csv("drop_a_events.csv", pairs)
    write_csv("drop_a_pairs.csv", list(group_pairs(pairs)))
    write_csv("drop_b_events.csv", missing)
    write_csv("drop_b_reconciliation.csv", reconcile)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    before = manifest()
    checks = []
    try:
        main(checks)
    finally:
        if checks:
            write_csv("baseline_check.csv", [{**CONDITIONS, **r} for r in checks])
        after = manifest()
        write_csv("sha256.csv", [
            dict(path=path, before=before.get(path), after=after.get(path),
                 match=before.get(path) == after.get(path))
            for path in sorted(before.keys() | after.keys())
        ])
        if before != after:
            raise SystemExit("STOP: protected files changed (see sha256.csv)")
