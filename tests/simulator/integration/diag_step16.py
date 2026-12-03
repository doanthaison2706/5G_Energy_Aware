"""Run: PYTHONPATH=simulator/src python3.12 -B tests/simulator/integration/diag_step16.py."""

import csv
import hashlib
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
from scipy.stats import spearmanr

import diag_step13 as step13
import diag_step14 as step14
import diag_step15 as step15
from energy5g_sim import Core, CoreControl, __version__, load
from energy5g_sim.connectivity import connection_step

OUT = step13.OUT.with_name("step16")
CONDITIONS = dict(core=__version__, srs="0.6.3", scenario="indoor_train.json", direction="B",
                  policy="all_on", theta_db=-8)
RESET_REASONS = ("lv", "neighbor_not_on", "handover_or_attach", "drop_a", "drop_b", "other")


def manifest():
    checksums = step13.hashes()
    for number in (13, 14, 15):
        for path in sorted(step13.OUT.with_name(f"step{number}").rglob("*")):
            if path.is_file():
                checksums[str(path.relative_to(step13.ROOT))] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
    return checksums


def write_csv(name, rows, fields=None):
    with (OUT / name).open("w", encoding="utf-8", newline="") as file:
        columns = fields or list(rows[0])
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


class Observer(step15.Trace):
    def __init__(self, core, cfg, on_mask):
        super().__init__(core, ~on_mask, detailed=False)
        self.cfg = cfg
        self.cell_n_ue = np.empty_like(self.u, dtype=np.int16)
        self.weak_streak = np.zeros(core._ue.serving.size, dtype=np.int32)
        self.samples = {}
        self.reset_events = defaultdict(list)

    def capture(self, code, offset, value):
        super().capture(code, offset, value)
        self.cell_n_ue[self.step - 1] = self.core._cell.n_ue

    def connection(self, result, state):
        # Temporary A3/RLF decisions are cleared before the state reaches Core.
        step = state["step"]
        assert step == self.step + 1
        old_serving = state["serving"]
        old_timer = state["t310_step"]
        active = (old_timer >= 0) | (result.t310_step >= 0)
        for event in result.events:
            if event["ev"] == "rlf" and event["phase"] == "start":
                active[event["ue"]] = True
        users = np.flatnonzero(active)
        regular = state["regular"]
        serving = old_serving[regular]
        sinr = state["sinr"]
        serving_sinr = sinr[regular, serving]
        below = serving_sinr < self.cfg.sinr_min_db
        if users.size:
            places = np.searchsorted(regular, users)
            assert np.array_equal(regular[places], users)
            powers = state["rsrp"][users]
            best = powers.argmax(axis=1)
            for j, (user, i) in enumerate(zip(users, places)):
                s, b = int(serving[i]), int(best[j])
                key = (step, int(user))
                delta = float(powers[j, b] - powers[j, s])
                pre = state["ttt_cnt"][user]
                eligible = state["neighbors"][i]
                timers = np.where(eligible, state["timers"][i], -1)
                post = result.ttt_cnt[user]
                reset_counts = self.resets(key, s, int(result.serving[user]), state, i, pre, timers,
                                           post, result.events)
                best_sinr = float(sinr[user, b])
                self.samples[key] = dict(
                    serving=s, best_cell=b, serving_sinr_db=float(serving_sinr[i]),
                    below_theta=bool(below[i]), low_streak_before=int(self.weak_streak[user]),
                    a3_entry_any=bool(np.any(eligible & state["enters"][i])),
                    ttt_pre_max=int(pre.max()), ttt_updated_max=int(timers.max()),
                    ttt_post_max=int(post.max()), delta_rsrp_db=delta,
                    best_sinr_db=best_sinr,
                    best_sinr_margin_db=best_sinr - self.cfg.sinr_min_db,
                    best_sinr_ge_theta=best_sinr >= self.cfg.sinr_min_db,
                    in_sync=bool(state["in_sync"][user]),
                    n311_before=int(state["n311_cnt"][user]), n311_after=int(result.n311_cnt[user]),
                    **{f"reset_{reason}": reset_counts[reason] for reason in RESET_REASONS},
                )
        stays_low = below & (result.serving[regular] == serving)
        self.weak_streak[regular] = np.where(stays_low, self.weak_streak[regular] + 1, 0)

    def resets(self, key, serving, post_serving, state, index, pre, timers, post, events):
        counts = Counter()
        for target in np.flatnonzero((pre >= 1) & (timers == -1)):
            if not state["on"][target]:
                reason = "neighbor_not_on"
            elif state["leaves"][index, target]:
                reason = "lv"
            else:
                reason = "other"
            counts[reason] += 1
            self.reset_events[key].append(dict(neighbor=target, cause=reason,
                                               ttt_before=pre[target], ttt_after=-1))
        terminal = np.flatnonzero((timers >= 1) & (post == -1))
        if terminal.size:
            drop = next((e["kind"] for e in events if e["ev"] == "drop" and e["ue"] == key[1]), None)
            reason = f"drop_{drop}" if drop in ("a", "b") else (
                "handover_or_attach" if post_serving != serving else "other"
            )
            counts[reason] += len(terminal)
            for target in terminal:
                self.reset_events[key].append(dict(neighbor=target, cause=reason,
                                                   ttt_before=timers[target], ttt_after=-1))
        if counts["other"]:
            self.flag("unclassified_ttt_reset", *key)
        return counts


def close_windows(events, last_step):
    pending, windows = {}, []
    dropped = {e["ue"] for e in events if e["ev"] == "drop"}
    for e in events:
        kind = e["ev"]
        if kind not in ("rlf", "drop", "handover"):
            continue
        user = e["ue"]
        if kind == "rlf" and e["phase"] == "start":
            assert user not in pending
            pending[user] = e["step"]
            continue
        if kind == "rlf":
            outcome = "in_sync" if e["phase"] == "stop" else None
        elif kind == "drop":
            outcome = f"drop_{e['kind']}"
        else:
            outcome = "handover" if e["ok"] else None
        if outcome and user in pending:
            windows.append((user, pending.pop(user), e["step"], outcome, user in dropped))
    windows.extend((u, start, last_step, "episode_end", u in dropped) for u, start in pending.items())
    return windows


def window_rows(meta, observer, events):
    windows, steps, resets = [], [], []
    for user, start, stop, outcome, has_drop in close_windows(events, observer.step):
        path = [observer.samples.pop((step, user)) for step in range(start, stop + 1)]
        info = dict(**meta, ue=user, t310_start=start, t310_end=stop, outcome=outcome,
                    ue_had_drop_episode=has_drop)
        span = len(path)
        low = sum(r["below_theta"] for r in path)
        entered = sum(r["a3_entry_any"] for r in path)
        indications = sum(r["in_sync"] for r in path)
        best_margin = np.array([r["best_sinr_margin_db"] for r in path])
        deltas = np.array([r["delta_rsrp_db"] for r in path])
        row = dict(
            **info, serving_at_start=path[0]["serving"], window_steps=span,
            continuous_low_before_start_steps=path[0]["low_streak_before"],
            low_steps=low, low_pct=100 * low / span, a3_entry_steps=entered,
            a3_entry_pct=100 * entered / span,
            ttt_max=max(r["ttt_updated_max"] for r in path),
            ttt_resets=sum(r[f"reset_{key}"] for r in path for key in RESET_REASONS),
            **{f"ttt_reset_{key}": sum(r[f"reset_{key}"] for r in path) for key in RESET_REASONS},
            best_differs_pct=100 * sum(r["best_cell"] != r["serving"] for r in path) / span,
            delta_mean_db=deltas.mean(), delta_p90_db=np.percentile(deltas, 90),
            best_sinr_ge_theta_pct=100 * np.mean(best_margin >= 0),
            best_sinr_margin_mean_db=best_margin.mean(), best_sinr_margin_min_db=best_margin.min(),
            in_sync_indications=indications, n311_before_max=max(r["n311_before"] for r in path),
            n311_after_max=max(r["n311_after"] for r in path),
        )
        if outcome == "drop_a" and (indications or span != 26):
            observer.flag("invalid_expiry_window", stop, user, f"in_sync={indications}, steps={span}")
        if outcome == "in_sync" and not path[-1]["in_sync"]:
            observer.flag("stop_without_in_sync", stop, user)
        windows.append(row)
        for step, sample in zip(range(start, stop + 1), path):
            steps.append(dict(**info, step=step, **sample))
            resets.extend(dict(**info, step=step, **event)
                          for event in observer.reset_events.pop((step, user), []))
    assert not observer.samples and not observer.reset_events
    return windows, steps, resets


def run_episode(args):
    cfg, ratio, seed = args
    cfg = replace(cfg, load_profile_ratios=(ratio,))
    meta = dict(**CONDITIONS, load=ratio, seed=seed)
    core = Core()
    core.reset(cfg, seed)
    cell_xy = core._cell.pos_m[:, :2].copy()
    ue_xy = core._ue.pos_m[:, :2]
    d2 = np.square(ue_xy[:, None, :] - cell_xy).sum(axis=2)
    nearest = np.bincount(d2.argmin(axis=1), minlength=len(cell_xy))
    initial = np.bincount(core._ue.serving[core._ue.serving >= 0], minlength=len(cell_xy))
    on_mask = ~step15.policy_mask(cfg, "all_on")
    obs = Observer(core, cfg, on_mask)
    control = CoreControl(~on_mask, np.full(len(cell_xy), cfg.layer_tx_max_dbm[0], dtype=np.float64))
    monitoring = sys.monitoring
    tool = 3
    py_return = monitoring.events.PY_RETURN
    callbacks = {Core._physics.__code__: obs.capture, connection_step.__code__: obs.connection}
    monitoring.use_tool_id(tool, "energy5g-step16")

    # The connection callback must see the original frame immediately below it.
    def dispatch(code, offset, result):
        if code == connection_step.__code__:
            return obs.connection(result, sys._getframe(1).f_locals)
        return obs.capture(code, offset, result)

    monitoring.register_callback(tool, py_return, dispatch)
    for code in callbacks:
        monitoring.set_local_events(tool, code, py_return)
    events = []
    try:
        while True:
            result = core.step(control)
            events.extend(result.events)
            if result.truncated:
                break
            assert not result.terminated
    finally:
        for code in callbacks:
            monitoring.set_local_events(tool, code, 0)
        monitoring.register_callback(tool, py_return, None)
        monitoring.free_tool_id(tool)
    assert obs.step == core._episode_steps
    end = next(e for e in result.events if e["ev"] == "episode_end")
    drop = [e for e in events if e["ev"] == "drop"]
    drop_users = {e["ue"] for e in drop}
    slots, users = np.where((obs.serving[:-1] >= 0) & (obs.serving[1:] < 0))
    trace_drops = set(zip(slots + 1, users))
    event_drops = {(e["step"], e["ue"]) for e in drop}
    if len(drop) != len(event_drops) or event_drops != trace_drops:
        obs.flag("drop_event_transition_mismatch", detail=f"events={len(drop)} trace={len(trace_drops)}")
    expiries = Counter((e["step"], e["ue"], e["cell"]) for e in events
                       if e["ev"] == "rlf" and e["phase"] == "expire")
    if expiries != Counter((e["step"], e["ue"], e["cell"]) for e in drop if e["kind"] == "a"):
        obs.flag("rlf_expiry_drop_a_mismatch")
    by_cell = Counter((e["cell"], e["kind"]) for e in drop)
    windows, steps, resets = window_rows(meta, obs, events)
    assert sum(r["outcome"] == "drop_a" for r in windows) == end["drop_a"]
    weak_ues = set(np.flatnonzero((obs.sinr < cfg.sinr_min_db).any(axis=0)))
    cohorts = dict(
        **meta, ues_seen_weak=len(weak_ues), weak_ues_without_drop=len(weak_ues - drop_users),
        weak_ues_without_drop_with_resolved_t310=len({
            r["ue"] for r in windows if not r["ue_had_drop_episode"]
            and r["outcome"] in ("in_sync", "handover")
        }),
        **{outcome: sum(r["outcome"] == outcome for r in windows)
           for outcome in ("drop_a", "drop_b", "in_sync", "handover", "episode_end")},
    )
    cells = []
    for cell, (x, y) in enumerate(cell_xy):
        cells.append(dict(
            **meta, cell=cell, x_m=x, y_m=y,
            outer_column=cell % cfg.layout_sites_per_row in (0, cfg.layout_sites_per_row - 1),
            nearest_wall_m=min(x, y, cfg.room_size_m[0] - x, cfg.room_size_m[1] - y),
            nearest_ue_reset=int(nearest[cell]), serving_ue_reset=int(initial[cell]),
            serving_minus_nearest_reset=int(initial[cell] - nearest[cell]),
            serving_ue_mean=float(obs.cell_n_ue[:, cell].mean()),
            u_ge_099_pct=100 * np.mean(obs.u[:, cell] >= 0.99),
            drop_a=by_cell[cell, "a"], drop_b=by_cell[cell, "b"],
        ))
    assert nearest.sum() == end["n_ue"] and obs.cell_n_ue.sum() == np.count_nonzero(obs.serving[1:] >= 0)
    kpi = dict(**meta, n_ue=end["n_ue"], latency_mean_ms=end["latency_mean_ms"],
               latency_p95_ms=end["latency_p95_ms"],
               latency_samples=int(np.isfinite(obs.sinr).sum()), ue_with_drop=len(drop_users),
               **{f"drop_{k}": sum(by_cell[c, k] for c in range(len(cell_xy))) for k in "abc"})
    print(f"{ratio:g} seed {seed}: a/b={kpi['drop_a']}/{kpi['drop_b']}, T310 windows={len(windows)}",
          flush=True)
    return kpi, windows, steps, resets, cells, cohorts, [{**meta, **r} for r in obs.issues]


def describe(windows):
    for ratio in (0.9, 1.0):
        for seed in (*range(10), "all_10"):
            ww = [r for r in windows if r["load"] == ratio
                  and (seed == "all_10" or r["seed"] == seed)]
            groups = {
                "drop_a": [r for r in ww if r["outcome"] == "drop_a"],
                "low_no_drop": [r for r in ww if not r["ue_had_drop_episode"]
                                and r["outcome"] in ("in_sync", "handover")],
                "in_sync_any_ue": [r for r in ww if r["outcome"] == "in_sync"],
                "handover_any_ue": [r for r in ww if r["outcome"] == "handover"],
            }
            first_metric = "window_steps"
            for group, rr in groups.items():
                if not rr:
                    continue
                keys = list(rr[0])
                for metric in keys[keys.index(first_metric):]:
                    values = [r[metric] for r in rr]
                    yield dict(**CONDITIONS, load=ratio, seed=seed, group=group, metric=metric,
                               n=len(values), median=np.median(values),
                               p90=np.percentile(values, 90), maximum=max(values))


def cell_summary(cells):
    for cell in range(12):
        rows = [r for r in cells if r["cell"] == cell]
        area = {k: rows[0][k] for k in ("cell", "x_m", "y_m", "outer_column", "nearest_wall_m")}
        yield dict(
            **CONDITIONS, load=1.0, seed="all_10", **area,
            nearest_ue_reset_mean=np.mean([r["nearest_ue_reset"] for r in rows]),
            serving_ue_reset_mean=np.mean([r["serving_ue_reset"] for r in rows]),
            seeds_serving_gt_nearest=sum(r["serving_minus_nearest_reset"] > 0 for r in rows),
            serving_ue_mean=np.mean([r["serving_ue_mean"] for r in rows]),
            u_ge_099_pct=np.mean([r["u_ge_099_pct"] for r in rows]),
            drop_a=sum(r["drop_a"] for r in rows), drop_b=sum(r["drop_b"] for r in rows),
        )


def correlations(cells, pooled):
    groups = [(str(seed), [r for r in cells if r["seed"] == seed], "nearest_ue_reset")
              for seed in range(10)]
    groups.extend([("pooled_seed_cell", cells, "nearest_ue_reset"),
                   ("cell_mean_across_seeds", pooled, "nearest_ue_reset_mean")])
    for group, rows, x in groups:
        a = [r[x] for r in rows]
        for metric in ("u_ge_099_pct", "drop_a"):
            b = [r[metric] for r in rows]
            rho = spearmanr(a, b).statistic if len(set(a)) > 1 and len(set(b)) > 1 else None
            yield dict(**CONDITIONS, load=1.0, group=group, x=x, y=metric, n=len(rows), rho=rho)


def main(issues, checks):
    cfg = load(step13.TRAIN)
    assert __version__ == "0.2.0" and cfg.sinr_min_db == -8 and cfg.rlf_n311 == 1
    assert "> **Bản 0.6.3," in step13.SRS.read_text(encoding="utf-8")
    old = {(float(r["load"]), int(r["seed"])): r for r in step14.read_csv(step15.OUT / "seeds.csv")
           if r["policy"] == "all_on" and r["load"] in ("0.9", "1.0")}
    windows, steps, resets, cells, cohorts = [], [], [], [], []
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = ((cfg, ratio, seed) for ratio in (0.9, 1.0) for seed in range(10))
        for kpi, ww, ss, rr, cc, cohort, ii in pool.map(run_episode, jobs):
            issues.extend(ii)
            step15.check(kpi, old[kpi["load"], kpi["seed"]], "step15",
                         ("n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop",
                          "latency_mean_ms", "latency_p95_ms", "latency_samples"), checks)
            windows.extend(ww)
            steps.extend(ss)
            resets.extend(rr)
            if kpi["load"] == 1.0:
                cells.extend(cc)
            cohorts.append(cohort)
    pooled = list(cell_summary(cells))
    write_csv("t310_windows.csv", windows)
    write_csv("t310_steps.csv", steps)
    write_csv("ttt_resets.csv", resets, [*CONDITIONS, "load", "seed", "ue", "t310_start",
                                         "t310_end", "outcome", "ue_had_drop_episode", "step",
                                         "neighbor", "cause", "ttt_before", "ttt_after"])
    write_csv("t310_summary.csv", list(describe(windows)))
    write_csv("cohorts.csv", cohorts)
    write_csv("cells_by_seed.csv", cells)
    write_csv("cells_summary.csv", pooled)
    write_csv("spearman.csv", list(correlations(cells, pooled)))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    before = manifest()
    issues, checks = [], []
    try:
        main(issues, checks)
    except Exception as exc:
        issues.append(dict(**CONDITIONS, kind=type(exc).__name__, detail=str(exc)))
        raise
    finally:
        write_csv("anomalies.csv", issues, [*CONDITIONS, "load", "seed", "step", "ue", "kind", "detail"])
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
