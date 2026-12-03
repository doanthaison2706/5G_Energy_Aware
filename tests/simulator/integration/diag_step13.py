"""Run with PYTHONPATH=simulator/src python3.12 -B tests/simulator/integration/diag_step13.py."""

import csv
import hashlib
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np

from energy5g_sim import Core, CoreControl, __version__, load
from energy5g_sim.connectivity import rlf_step_counts
from energy5g_sim.link import sinr_matrix
from energy5g_sim.propagation.fields import normal_cdf, p_los, sample_field
from energy5g_sim.state import Mode

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "_out" / "step13"
TRAIN = ROOT / "configs/scenarios/indoor_train.json"
SRS = ROOT / "3GPP/Hiện hành/SRS_Indoor.md"
BASELINE = HERE / "_out" / "step12" / "summary.csv"
BASELINE_FIELDS = (
    "n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "drop_per_ue",
    "latency_mean_ms", "latency_samples",
)


def hashes():
    files = [
        SRS, ROOT / "docs/spec/SRS_Indoor.md", TRAIN, SRS.with_name(TRAIN.name),
        *sorted(path for path in (ROOT / "simulator/src").rglob("*") if path.is_file()),
    ]
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files}


def write_csv(name, rows, fields=None):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class Trace:
    """Read Core attributes on physics return, before Core.step advances u_prev."""

    def __init__(self, core, cfg):
        self.core = core
        self.cfg = cfg
        ue, cell = core._ue, core._cell
        steps, (users, cells) = core._episode_steps, ue.rsrp_dbm.shape
        self.step = 0
        self.serving = np.empty((steps + 1, users), dtype=np.int16)
        self.serving[0] = ue.serving
        self.sinr = np.full((steps + 1, users), np.nan)
        self.rsrp = np.empty((steps + 1, users, cells))
        self.pos = np.empty((steps + 1, users, 2))
        self.n_ue = np.empty((steps + 1, cells), dtype=np.int16)
        self.u_prev = np.empty((steps + 1, cells))
        self.old_serving, self.old_counts, self.old_ttt = ue.serving, cell.n_ue, ue.ttt_cnt
        self.disconnects = {}
        self.noise = -174 + 10 * np.log10(cfg.scs_khz * 1000) + cfg.nf_db
        self.tx_per_re = cell.tx_dbm.copy() - 10.0 * np.log10(12.0 * cfg.n_rb)
        self.w_out, self.w_in, self.interval = rlf_step_counts(cfg.physics_step_s)
        self.theta = cfg.sinr_min_db
        self.theta_in = self.theta + cfg.rlf_in_sync_offset_db
        self.t310_limit = round(cfg.rlf_timer_s / cfg.physics_step_s)
        self.ttt_limit = round(cfg.ho_ttt_ms / (cfg.physics_step_s * 1000.0))
        assert (self.w_out, self.w_in, self.interval, self.t310_limit, self.ttt_limit) == (
            10, 5, 1, 25, 8,
        )

    def capture(self, _code, _offset, _return):
        self.step += 1
        step, cfg = self.step, self.cfg
        ue, cell = self.core._ue, self.core._cell
        assert np.all(cell.mode == Mode.on)
        self.rsrp[step], self.pos[step] = ue.rsrp_dbm, ue.pos_m[:, :2]
        self.n_ue[step], self.u_prev[step] = self.old_counts, cell.u_prev_ratio
        self.serving[step] = ue.serving
        self.sinr[step] = ue.sinr_db

        # The post-connectivity serving SINR belongs to a different link after a HO/drop.
        changed = np.flatnonzero((self.old_serving >= 0) & (ue.serving != self.old_serving))
        if changed.size:
            sinr = sinr_matrix(ue.rsrp_dbm[changed], cell.u_prev_ratio, cfg.scs_khz, cfg.nf_db)
            self.sinr[step, changed] = sinr[np.arange(changed.size), self.old_serving[changed]]
            for user, row in zip(changed, sinr):
                if ue.serving[user] == -1:
                    self.disconnects[step, int(user)] = (
                        int(self.old_serving[user]), self.old_ttt[user].copy(), row.copy(),
                    )
        self.sinr[step, self.old_serving < 0] = np.nan
        self.old_serving, self.old_counts, self.old_ttt = ue.serving, cell.n_ue, ue.ttt_cnt

    def point(self, step, user, serving, prefix):
        rsrp = self.rsrp[step, user]
        best = int(rsrp.argmax())
        delta = rsrp[best] - rsrp[serving]
        a3_entry = self.cfg.ho_a3_offset_db + self.cfg.ho_hysteresis_db
        sinr = self.sinr[step, user]
        snr = rsrp[serving] - self.noise
        pos = self.pos[step, user]
        cell_xy = self.core._cell.pos_m[serving, :2]

        # History excludes the event sample. Pairs use the event's serving cell throughout.
        prior = slice(max(1, step - 25), step)
        positions = self.pos[prior, user]
        distances = np.hypot(*(positions - cell_xy).T)
        field = self.core._channel._fields["field_los"][serving]
        los = normal_cdf(sample_field(field, positions, 10.0)) < p_los(distances)
        loss = self.tx_per_re[serving] - self.rsrp[prior, user, serving]
        recent = self.sinr[max(1, step - 10):step, user]
        finite = recent[np.isfinite(recent)]
        declines = [
            recent[:-lag] - recent[lag:] for lag in range(1, min(5, recent.size - 1) + 1)
        ]
        decline = np.concatenate(declines) if declines else np.empty(0)
        decline = decline[np.isfinite(decline)]
        out_slots = np.arange(step - self.w_out + 1, step + 1)
        ring_order = out_slots[np.argsort((out_slots - 1) % self.w_out)]
        out_mean = self.sinr[ring_order, user].mean()
        in_mean = self.sinr[step - np.arange(self.w_in), user].mean()
        values = {
            "sinr_db": sinr, "snr_db": snr, "snr_minus_sinr_db": snr - sinr,
            "rsrp_dbm": rsrp[serving], "best_cell": best, "serving_is_best": best == serving,
            "delta_rsrp_db": delta, "a3_dead_zone": 0 < delta <= a3_entry,
            "delta_gt_4db": delta > a3_entry, "n_ue": int(self.n_ue[step, serving]),
            "u_prev": self.u_prev[step, serving], "x_m": pos[0], "y_m": pos[1],
            "d2d_m": np.hypot(*(pos - cell_xy)), "prior_los_samples": len(los),
            "prior_los_flips": int(np.count_nonzero(np.diff(los))),
            "prior_max_loss_jump_db": np.abs(np.diff(loss)).max() if loss.size >= 2 else None,
            "prior_sinr_samples": finite.size, "prior_min_sinr_db": finite.min() if finite.size else None,
            "prior_abrupt_decline": bool((decline > 6).any()) if decline.size else None,
            "prior_max_sinr_decline_db": max(0, decline.max()) if decline.size else None,
            "rlf_out_mean_db": out_mean, "rlf_in_mean_db": in_mean,
            "rlf_out_snr_mean_db": self.rsrp[out_slots, user, serving].mean() - self.noise,
            "rlf_in_sync": in_mean >= self.theta_in,
            "rlf_out_of_sync": in_mean < self.theta_in and out_mean < self.theta,
        }
        return {f"{prefix}_{name}": value for name, value in values.items()}

    def expiry_candidates(self, step, user, serving, previous_ttt, sinr):
        # Same-step A3 update (step11), before the drop resets these timers.
        rsrp = self.rsrp[step, user]
        threshold = rsrp[serving] + self.cfg.ho_a3_offset_db
        hys = self.cfg.ho_hysteresis_db
        enters = rsrp - hys > threshold
        leaves = rsrp + hys < threshold
        ttt = np.where(previous_ttt < 0, np.where(enters, 0, -1),
                       np.where(leaves, -1, previous_ttt + 1))
        ttt[serving] = -1
        ready = np.flatnonzero(ttt >= self.ttt_limit)
        target = int(ready[rsrp[ready].argmax()]) if ready.size else None
        return {
            "expiry_ttt_ready_count": ready.size,
            "expiry_ttt_sinr_eligible_count": int(np.count_nonzero(sinr[ready] >= self.theta)),
            "expiry_any_eligible_ho": bool((sinr[ready] >= self.theta).any()),
            "expiry_selected_ho_eligible": bool(target is not None and sinr[target] >= self.theta),
            "expiry_ho_target": target,
            "expiry_ho_target_ttt": int(ttt[target]) if target is not None else None,
            "expiry_ho_target_sinr_db": sinr[target] if target is not None else None,
        }


class Episode:
    def __init__(self, seed, trace):
        self.seed, self.trace = seed, trace
        self.starts = {}
        self.a, self.b, self.anomalies = [], [], []
        self.counts = Counter()
        self.dropped_users = set()
        self.n_ue_mean = trace.n_ue[1:].mean(axis=0)
        self.u_prev_mean = trace.u_prev[1:].mean(axis=0)

    def flag(self, kind, step, ue=None, detail=""):
        self.anomalies.append(dict(seed=self.seed, step=step, ue=ue, kind=kind, detail=detail))

    def consume(self, events, kpi, end_step):
        t = self.trace
        drops = [e for e in events if e["ev"] == "drop"]
        expiries = Counter((e["step"], e["ue"], e["cell"]) for e in events
                           if e["ev"] == "rlf" and e["phase"] == "expire")
        failed_ho = {(e["step"], e["ue"]): e for e in events
                     if e["ev"] == "handover" and not e["ok"]}
        drop_counts = Counter(e["kind"] for e in drops)
        self.counts.update(drop_counts)
        if any(drop_counts[k] != kpi[f"drop_{k}"] for k in "abc"):
            self.flag("events_vs_kpi", end_step, detail=str(dict(drop_counts)))
        if expiries != Counter((e["step"], e["ue"], e["cell"]) for e in drops if e["kind"] == "a"):
            self.flag("expire_events_vs_drop_a", end_step, detail=str(dict(expiries)))
        if len(failed_ho) != drop_counts["b"] or len(failed_ho) != kpi["ho_fail"]:
            self.flag("failed_handover_events_vs_drop_b", end_step, detail=str(len(failed_ho)))
        keys = {(e["step"], e["ue"]) for e in drops}
        if len(keys) != len(drops):
            self.flag("duplicate_drop_events", end_step, detail=str(len(drops)))
        for e in events:
            step, ev = e["step"], e["ev"]
            if ev not in ("rlf", "handover", "drop"):
                continue
            user = e["ue"]
            if ev == "rlf":
                if e["phase"] == "start":
                    self.starts[user] = (step, e["cell"])
                elif e["phase"] == "stop":
                    self.starts.pop(user, None)
            elif ev == "handover" and e["ok"]:
                self.starts.pop(user, None)
            elif ev == "drop":
                self.dropped_users.add(user)
                start = self.starts.pop(user, None)
                serving = e["cell"]
                row = dict(seed=self.seed, ue=user, step=step, serving=serving)
                radio = t.disconnects.pop((step, user), None)
                if radio is None or radio[0] != serving:
                    self.flag("drop_event_vs_serving_transition", step, user, str(serving))
                    continue
                if e["kind"] == "a":
                    if start != (step - t.t310_limit, serving):
                        self.flag("unmatched_t310_start", step, user, str(start))
                        continue
                    self.a.append(self.drop_a(row, start[0], radio))
                if e["kind"] == "b":
                    ho = failed_ho.get((step, user))
                    if ho is None or ho["from"] != serving:
                        self.flag("missing_failed_handover", step, user)
                        continue
                    target = ho["to"]
                    assert ho["sinr_db"] == radio[2][target] < t.theta
                    rsrp = t.rsrp[step, user]
                    self.b.append({
                        **row, "handover_type": "forced" if ho["forced"] else "regular",
                        "target": target, "target_sinr_db": ho["sinr_db"],
                        "target_minus_serving_rsrp_db": rsrp[target] - rsrp[serving],
                    })

    def drop_a(self, row, start, radio):
        t = self.trace
        step, user, serving = row["step"], row["ue"], row["serving"]
        assert (t.serving[start - t.w_out:step, user] == serving).all()
        row.update(t310_start_step=start, **t.point(start, user, serving, "start"),
                   **t.point(step, user, serving, "expiry"))
        row.update(t.expiry_candidates(step, user, serving, radio[1], radio[2]))
        n_mean, u_mean = self.n_ue_mean[serving], self.u_prev_mean[serving]
        row.update({
            "serving_episode_mean_n_ue": n_mean, "serving_episode_mean_u_prev": u_mean,
            "start_n_ue_minus_episode_mean": row["start_n_ue"] - n_mean,
            "start_u_prev_minus_episode_mean": row["start_u_prev"] - u_mean,
            "expiry_n_ue_minus_episode_mean": row["expiry_n_ue"] - n_mean,
            "expiry_u_prev_minus_episode_mean": row["expiry_u_prev"] - u_mean,
            "expiry_window_buffer": (
                row["expiry_rlf_out_mean_db"] >= t.theta
                and row["expiry_rlf_in_mean_db"] < t.theta_in
            ),
            "expiry_instant_buffer": t.theta <= row["expiry_sinr_db"] < t.theta_in,
        })
        if not row["start_rlf_out_of_sync"]:
            self.flag("start_without_window_out_of_sync", step, user, str(start))
        if row["start_sinr_db"] >= t.theta:
            self.flag("start_instant_sinr_ge_theta", step, user, str(start))
        if row["expiry_window_buffer"]:
            self.flag("expiry_window_out_mean_ge_theta", step, user)
        if row["expiry_rlf_in_sync"]:
            self.flag("expiry_with_in_sync", step, user)
        next_connected = np.flatnonzero(t.serving[step + 1:, user] >= 0)
        delay = int(next_connected[0]) + 1 if next_connected.size else None
        cell = int(t.serving[step + delay, user]) if delay is not None else None
        row.update(reattach_step=step + delay if delay is not None else None, reattach_cell=cell,
                   reattach_delay_steps=delay, reattach_to_start_rsrp_best=cell == row["start_best_cell"],
                   reattach_to_old_serving=cell == serving, reattached=cell is not None)
        return row


def run_episode(cfg, control, seed):
    started = perf_counter()
    core = Core()
    core.reset(cfg, seed)
    trace = Trace(core, cfg)
    clock = sys.monitoring
    tool = 3
    code = Core._physics.__code__
    clock.use_tool_id(tool, "energy5g-step13")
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

    episode = Episode(seed, trace)
    for events, kpi, step in results:
        episode.consume(events, kpi, step)
    for step, user in trace.disconnects:
        episode.flag("serving_transition_without_drop_event", step, user)
    end = next(e for e in result.events if e["ev"] == "episode_end")
    if any(episode.counts[k] != end[f"drop_{k}"] for k in "abc"):
        episode.flag("episode_end_vs_drop_events", trace.step)
    if (len(episode.a), len(episode.b)) != (end["drop_a"], end["drop_b"]):
        episode.flag("diagnostic_rows_vs_episode_end", trace.step)
    samples = np.concatenate(core._episode_kpi._latency_samples)
    row = {
        "seed": seed, "n_ue": end["n_ue"], **{f"drop_{k}": episode.counts[k] for k in "abc"},
        "ue_with_drop": len(episode.dropped_users), "drop_per_ue": sum(episode.counts.values()) / end["n_ue"],
        "latency_mean_ms": end["latency_mean_ms"], "latency_samples": samples.size,
        "latency_p95_ms": end["latency_p95_ms"], "runtime_s": perf_counter() - started,
    }
    assert float(samples.mean()) == row["latency_mean_ms"]
    assert float(np.percentile(samples, 95)) == row["latency_p95_ms"]
    print(f"Seed {seed}: " + str(row), flush=True)
    return row, episode.a, episode.b, episode.anomalies, samples


def pooled(label, episodes):
    rows = [episode[0] for episode in episodes]
    totals = {key: sum(row[key] for row in rows) for key in (
        "n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "latency_samples", "runtime_s",
    )}
    return {
        "seed": label, **totals,
        "drop_per_ue": sum(totals[f"drop_{k}"] for k in "abc") / totals["n_ue"],
        "latency_mean_ms": sum(row["latency_mean_ms"] * row["latency_samples"] for row in rows)
        / totals["latency_samples"],
        "latency_p95_ms": float(np.percentile(np.concatenate([ep[4] for ep in episodes]), 95)),
    }


def compare(row, historical_seed, baseline, comparisons):
    for metric in (*BASELINE_FIELDS, "runtime_s"):
        actual, expected = row[metric], baseline[historical_seed][metric]
        matched = "not_comparable" if metric == "runtime_s" else actual == float(expected)
        comparisons.append(dict(seed=row["seed"], metric=metric, step12=expected,
                                step13=actual, match=matched))
    if any(r["match"] is False for r in comparisons):
        raise SystemExit(f"STOP: seed {row['seed']} differs from step12 (see step12_check.csv)")


def distributions(label, a, b, samples):
    rows = []
    for source, series in (("drop_a", a), ("drop_b", b)):
        if series:
            for key in series[0]:
                if key in ("seed", "ue", "step", "t310_start_step", "serving", "target",
                           "reattach_step", "reattach_cell") or key.endswith(("_cell", "_target")):
                    continue
                values = [row[key] for row in series if row[key] is not None]
                if values and isinstance(values[0], (int, float, np.integer, np.floating)) and not (
                    isinstance(values[0], (bool, np.bool_))
                ):
                    rows.append((source, key, np.asarray(values)))
    rows.append(("connected_ue_steps", "latency_ms", samples))
    return [dict(seed=label, source=source, metric=metric, n=values.size, mean=float(values.mean()),
                 median=float(np.median(values)), p10=float(np.percentile(values, 10)),
                 p90=float(np.percentile(values, 90))) for source, metric, values in rows]


def write_results(episodes, first_three):
    summaries = []
    stats = []
    for group in ([episode] for episode in episodes):
        summaries.append((group[0][0], group))
    summaries.extend([(first_three, episodes[:3]), (pooled("all_10", episodes), episodes)])
    ratios = []
    for summary, group in summaries:
        a = [row for ep in group for row in ep[1]]
        b = [row for ep in group for row in ep[2]]
        samples = group[0][4] if len(group) == 1 else np.concatenate([ep[4] for ep in group])
        label = summary["seed"]
        stats.extend(distributions(label, a, b, samples))
        measures = {
            **{name: [row[name] for row in a] for name in (
                "expiry_window_buffer", "expiry_instant_buffer", "expiry_any_eligible_ho",
                "expiry_selected_ho_eligible", "reattached", "reattach_to_start_rsrp_best",
                "reattach_to_old_serving",
            )},
            **{f"b_{kind}": [row["handover_type"] == kind for row in b]
               for kind in ("regular", "forced")},
        }
        for prefix in ("start", "expiry"):
            for key in ("serving_is_best", "a3_dead_zone", "delta_gt_4db", "prior_abrupt_decline",
                        "rlf_out_of_sync", "rlf_in_sync"):
                name = f"{prefix}_{key}"
                measures[name] = [row[name] for row in a if row[name] is not None]
            measures[f"{prefix}_snr_ge_theta"] = [row[f"{prefix}_snr_db"] >= -8 for row in a]
            measures[f"{prefix}_sinr_lt_theta"] = [row[f"{prefix}_sinr_db"] < -8 for row in a]
            measures[f"{prefix}_any_prior_los_flip"] = [
                row[f"{prefix}_prior_los_flips"] > 0 for row in a
            ]
        for metric, values in measures.items():
            count = sum(map(bool, values))
            ratios.append(dict(seed=label, metric=metric, numerator=count, denominator=len(values),
                               rate=count / len(values) if values else None))

    write_csv("summary.csv", [row for row, _ in summaries])
    write_csv("drop_ratios.csv", ratios)
    write_csv("continuous.csv", stats)
    write_csv("drops_a.csv", [row for ep in episodes for row in ep[1]])
    write_csv("drops_b.csv", [row for ep in episodes for row in ep[2]])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    before = hashes()
    comparisons, episodes = [], []
    try:
        assert __version__ == "0.2.0"
        assert "> **Bản 0.6.3," in SRS.read_text(encoding="utf-8")
        cfg = replace(load(TRAIN), load_profile_ratios=(1.0,))
        assert (cfg.sinr_min_db, cfg.rlf_n310, cfg.rlf_n311) == (-8, 1, 1)
        size = cfg.layout_rows * cfg.layout_sites_per_row * cfg.cells_per_site
        control = CoreControl(
            np.zeros(size, dtype=bool), np.full(size, cfg.layer_tx_max_dbm[0], dtype=np.float64)
        )
        with BASELINE.open(newline="", encoding="utf-8") as file:
            baseline = {row["seed"]: row for row in csv.DictReader(file)}
        for seed in range(10):
            episode = run_episode(cfg, control, seed)
            episodes.append(episode)
            if seed <= 2:
                compare(episode[0], str(seed), baseline, comparisons)
            if seed == 2:
                first_three = pooled("all_0_2", episodes)
                compare(first_three, "all", baseline, comparisons)
                print("Step12 gate passed: 32 exact numeric comparisons", flush=True)
        write_results(episodes, first_three)
    finally:
        if comparisons:
            write_csv("step12_check.csv", comparisons)
        write_csv("anomalies.csv", [row for ep in episodes for row in ep[3]],
                  ["seed", "step", "ue", "kind", "detail"])
        after = hashes()
        write_csv("sha256.csv", [
            dict(path=path, before=before.get(path), after=after.get(path),
                 match=before.get(path) == after.get(path))
            for path in sorted(before.keys() | after.keys())
        ])
        if before != after:
            raise SystemExit("STOP: protected files changed (see sha256.csv)")


if __name__ == "__main__":
    main()
