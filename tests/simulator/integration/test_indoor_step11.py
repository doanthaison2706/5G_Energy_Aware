"""Opt-in A3/TTT evidence at the start and expiry of T310."""

import csv
import os
from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import Core
from energy5g_sim.engine.design import design_rate
from energy5g_sim.link import sinr_matrix
from energy5g_sim.state import Mode

OUT = Path(__file__).parent / "_out" / "step11"
CONFIGS = {"C0": -6, "C1": -8}


def _a3_enters(rsrp, serving, cfg):
    enters = rsrp - cfg.ho_hysteresis_db > rsrp[..., serving, None] + cfg.ho_a3_offset_db
    enters[..., serving] = False
    return enters


def _expiry_ttt(rsrp, serving, previous, cfg):
    # Drop resets the counters. Reconstruct the A3 update before the RLF decision.
    leaves = rsrp + cfg.ho_hysteresis_db < rsrp[serving] + cfg.ho_a3_offset_db
    starts = np.where(_a3_enters(rsrp, serving, cfg), 0, -1)
    timers = np.where(previous < 0, starts, np.where(leaves, -1, previous + 1))
    timers[serving] = -1
    return timers


def _longest_run(hits):
    edges = np.diff(hits, prepend=False, append=False)
    return int(np.diff(np.flatnonzero(edges))[::2].max(initial=0))


class MeasuredCore(Core):
    def capture(self, key, cfg):
        self.key = key
        self.steps = 0
        self.t310_limit = round(cfg.rlf_timer_s / cfg.physics_step_s)
        self.ttt_limit = round(cfg.ho_ttt_ms / (cfg.physics_step_s * 1000))
        shape = (self.t310_limit + 1, *self._ue.rsrp_dbm.shape)
        self.rsrp = np.empty(shape)
        self.sinr = np.empty(shape)
        self.ttt = np.empty(shape, dtype=int)
        self.serving = np.empty(shape[:2], dtype=int)
        self.t310 = np.empty(shape[:2], dtype=int)
        self.handover = np.empty(shape[:2], dtype=bool)
        self.u_prev = np.empty((shape[0], shape[2]))
        self.drop_rows = []
        self.pending = {}
        self.previous_drop = {}
        self.previous_a = {}

    def _radio(self, cfg, channel, cell, pos):
        rsrp, self.radio_sinr = super()._radio(cfg, channel, cell, pos)
        return rsrp, self.radio_sinr

    def _physics(self, cfg, step, newly_sleeping):
        ue = self._ue
        old_serving, old_ttt, old_t310 = ue.serving, ue.ttt_cnt, ue.t310_step
        result = super()._physics(cfg, step, newly_sleeping)
        assert step == self.steps + 1
        self.steps = step
        slot = step % len(self.rsrp)
        self.rsrp[slot], self.sinr[slot], self.ttt[slot] = ue.rsrp_dbm, self.radio_sinr, ue.ttt_cnt
        self.serving[slot], self.t310[slot] = old_serving, old_t310
        self.u_prev[slot] = self._cell.u_prev_ratio
        assert np.all(self._cell.mode == Mode.on)
        assert np.isfinite(self.rsrp[slot]).all() and np.isfinite(self.sinr[slot]).all()
        assert np.all((0 <= self.u_prev[slot]) & (self.u_prev[slot] <= 1))

        for user in np.flatnonzero((old_serving < 0) & (ue.serving >= 0)):
            if row := self.pending.pop(user, None):
                row["reattach_step"] = step
                row["reattach_cell"] = int(ue.serving[user])
                row["same_serving"] = row["reattach_cell"] == row["serving"]

        handovers = {event["ue"]: event for event in result[0] if event["ev"] == "handover"}
        drops = [event for event in result[0] if event["ev"] == "drop"]
        failed = {user for user, event in handovers.items() if not event["ok"]}
        assert failed == {event["ue"] for event in drops if event["kind"] == "b"}
        assert len(drops) == len({event["ue"] for event in drops})
        self.handover[slot].fill(False)
        self.handover[slot, list(handovers)] = True

        for event in drops:
            user, serving, kind = event["ue"], event["cell"], event["kind"]
            assert event["step"] == step and old_serving[user] == serving >= 0
            assert ue.serving[user] == -1 and ue.backlog_bit[user] == 0
            assert np.all(ue.ttt_cnt[user] == -1) and user not in self.pending
            row = {
                **self.key, "theta_db": cfg.sinr_min_db, "step": step, "ue": user,
                "serving": serving, "kind": kind, "reattach_step": None, "reattach_cell": None,
                "same_serving": None,
            }
            if kind == "a":
                prev = self.previous_drop.get(user, {})
                prev_a = self.previous_a.get(user, {})
                row.update(self._rlf_evidence(cfg, step, user, serving, old_ttt[user]))
                row.update(
                    prev_drop_kind=prev.get("kind"),
                    prev_reattach_cell=prev.get("reattach_cell"),
                    prev_a_reattach_cell=prev_a.get("reattach_cell"),
                )
                self.previous_a[user] = row
            else:
                assert kind == "b"
                ho = handovers[user]
                target = ho["to"]
                assert not ho["forced"] and ho["from"] == serving
                assert ho["sinr_db"] == self.sinr[slot, user, target] < cfg.sinr_min_db
                row.update(target=target, target_sinr_db=ho["sinr_db"])
            self.previous_drop[user] = self.pending[user] = row
            self.drop_rows.append(row)
        return result

    def _point(self, cfg, slot, user, serving, ttt):
        rsrp, sinr = self.rsrp[slot, user], self.sinr[slot, user]
        best = int(np.argmax(rsrp))
        return {
            "best": best, "serving_is_best": serving == best,
            "delta_rsrp_db": rsrp[best] - rsrp[serving],
            "sinr_serving_db": sinr[serving], "sinr_best_db": sinr[best],
            "gain_sinr_db": sinr[best] - sinr[serving],
            "e_best": bool(_a3_enters(rsrp, serving, cfg)[best]), "ttt_best": int(ttt[best]),
        }

    def _rlf_evidence(self, cfg, step, user, serving, old_ttt):
        start = step - self.t310_limit
        slots = np.arange(start, step) % len(self.rsrp)
        first, last = slots[0], step % len(self.rsrp)
        assert start >= 1 and np.all(self.serving[slots, user] == serving)
        assert np.array_equal(self.t310[slots, user], np.arange(-1, self.t310_limit - 1))
        assert self.t310[last, user] == self.t310_limit - 1
        start_point = self._point(cfg, first, user, serving, self.ttt[first, user])
        assert start_point["sinr_serving_db"] < cfg.sinr_min_db
        expiry_ttt = _expiry_ttt(self.rsrp[last, user], serving, old_ttt, cfg)
        expiry_point = self._point(cfg, last, user, serving, expiry_ttt)

        best = start_point["best"]
        enters = _a3_enters(self.rsrp[slots, user], serving, cfg)
        timers = self.ttt[slots, user]
        ready = expiry_ttt >= self.ttt_limit
        strengths = np.where(ready, self.rsrp[last, user], -np.inf)
        target = int(np.argmax(strengths)) if ready.any() else None
        target_sinr = None if target is None else self.sinr[last, user, target]
        u = self.u_prev[first].copy()
        u[best] = 0
        without_best = sinr_matrix(
            self.rsrp[first, user, None], u, cfg.scs_khz, cfg.nf_db,
        )[0, serving]
        assert np.isfinite(without_best) and without_best >= start_point["sinr_serving_db"] - 1e-9
        return {
            "start_step": start, "ttt_limit": self.ttt_limit,
            **{f"start_{name}": value for name, value in start_point.items()},
            **{f"expiry_{name}": value for name, value in expiry_point.items()},
            "expiry_ttt_best_before_a3": int(old_ttt[expiry_point["best"]]),
            "start_best_u_prev": self.u_prev[first, best],
            "start_sinr_serving_without_best_db": without_best,
            "t310_e_longest_start_best": _longest_run(enters[:, best]),
            "t310_e_any_neighbor": bool(enters.any()),
            "t310_max_ttt_start_best": int(timers[:, best].max()),
            "t310_max_ttt_any_neighbor": int(timers.max()),
            "t310_ho_attempts": int(self.handover[slots, user].sum()),
            "expiry_ho_attempt": bool(self.handover[last, user]),
            "expiry_ready_target": target,
            "expiry_ready_target_ttt": None if target is None else int(expiry_ttt[target]),
            "expiry_ready_target_sinr_db": target_sinr,
        }


def _episode(cfg, key, control):
    started = perf_counter()
    core = MeasuredCore()
    core.reset(cfg, key["seed"])
    core.capture(key, cfg)
    _, rate = design_rate(cfg)
    assert core._demand_bps == rate * cfg.traffic_scale and not control.sleep.any()
    controls = round(cfg.episode_length_s / cfg.control_step_s)
    for index in range(1, controls + 1):
        result = core.step(control)
        assert result.info["step_index"] == index and not result.terminated
        assert result.truncated == (index == controls)
    assert result.obs.sim_time_s == cfg.episode_length_s and core.steps == core._episode_steps
    kpi = core.get_kpi_raw_episode()
    counts = Counter(row["kind"] for row in core.drop_rows)
    assert np.isfinite(list(vars(kpi).values())).all()
    assert (counts["a"], counts["b"], counts["c"]) == (kpi.drop_a, kpi.drop_b, kpi.drop_c)
    assert kpi.drop_b == kpi.ho_fail and kpi.drop_c == 0
    for row in core.drop_rows:
        if row["kind"] == "a":
            attach = row["reattach_cell"]
            row["reattach_is_start_best"] = None if attach is None else attach == row["start_best"]
            for label, cell_key in (
                ("prev", "prev_reattach_cell"), ("prev_a", "prev_a_reattach_cell"),
            ):
                previous = row[cell_key]
                row[f"reattach_is_{label}_reattach"] = (
                    None if attach is None or previous is None else attach == previous
                )
    return {
        **key, "kpi_drop_a": kpi.drop_a, "kpi_drop_b": kpi.drop_b, "kpi_drop_c": kpi.drop_c,
        "steps": core.steps, "runtime_s": perf_counter() - started,
    }, core.drop_rows


def _rate(name, conditions):
    values = [bool(value) for value in conditions if value is not None]
    yes, total = sum(values), len(values)
    return {
        name: yes, f"{name}_n": total, f"{name}_pct": 100 * yes / total if total else None,
    }


def _point_summary(prefix, drops):
    deltas = np.array([row[f"{prefix}_delta_rsrp_db"] for row in drops])
    gains = np.array([row[f"{prefix}_gain_sinr_db"] for row in drops])
    above = [row[f"{prefix}_sinr_best_db"] >= row["theta_db"] for row in drops]
    crosses = [
        row[f"{prefix}_sinr_serving_db"] < row["theta_db"] <= row[f"{prefix}_sinr_best_db"]
        for row in drops
    ]
    result = {
        **_rate(f"{prefix}_serving_is_best", (row[f"{prefix}_serving_is_best"] for row in drops)),
        **_rate(f"{prefix}_gain_ge0", gains >= 0),
        f"{prefix}_gain_lt0": int((gains < 0).sum()),
        f"{prefix}_gain_gt0": int((gains > 0).sum()),
        **_rate(f"{prefix}_best_ge_theta", above),
        **_rate(f"{prefix}_crosses_theta", crosses),
    }
    bins = np.searchsorted([0, 2, 4, 6], deltas, side="left")
    names = ("le0", "0_to_2", "2_to_4", "4_to_6", "gt6")
    result.update({
        f"{prefix}_delta_{name}": int((bins == index).sum()) for index, name in enumerate(names)
    })
    return result


def _summary(key, episodes, rows):
    a = [row for row in rows if row["kind"] == "a"]
    b = [row for row in rows if row["kind"] == "b"]
    target_sinrs = [row["target_sinr_db"] for row in b]
    same_before = [row["same_serving"] for row in a]
    same_prev = [row["reattach_is_prev_reattach"] for row in a]
    same_prev_a = [row["reattach_is_prev_a_reattach"] for row in a]
    assert len(a) == sum(ep["kpi_drop_a"] for ep in episodes)
    assert len(b) == sum(ep["kpi_drop_b"] for ep in episodes)
    return {
        **key, "drop_a": len(a), "drop_b": len(b),
        "target_sinr_b_min_db": min(target_sinrs, default=None),
        "target_sinr_b_max_db": max(target_sinrs, default=None),
        **_point_summary("start", a), **_point_summary("expiry", a),
        **_rate("start_e_best", (row["start_e_best"] for row in a)),
        **_rate("t310_e_start_best", (row["t310_e_longest_start_best"] > 0 for row in a)),
        **_rate("t310_e_any_neighbor", (row["t310_e_any_neighbor"] for row in a)),
        **_rate("t310_ttt_start_best_without_ho", (
            row["t310_max_ttt_start_best"] >= row["ttt_limit"] and not row["t310_ho_attempts"]
            for row in a
        )),
        **_rate("t310_ttt_any_without_ho", (
            row["t310_max_ttt_any_neighbor"] >= row["ttt_limit"] and not row["t310_ho_attempts"]
            for row in a
        )),
        **_rate("expiry_ttt_any_without_ho", (
            row["expiry_ready_target"] is not None and not row["expiry_ho_attempt"] for row in a
        )),
        **_rate("start_recovers_without_best", (
            row["start_sinr_serving_without_best_db"] >= row["theta_db"]
            for row in a if not row["start_serving_is_best"]
        )),
        **_rate("reattach_is_start_best", (row["reattach_is_start_best"] for row in a)),
        **_rate("reattach_is_serving", same_before),
        **_rate("reattach_is_prev_reattach", same_prev),
        **_rate("reattach_is_prev_a_reattach", same_prev_a),
        **{field: sum(ep[field] for ep in episodes) for field in (
            "kpi_drop_a", "kpi_drop_b", "kpi_drop_c", "steps", "runtime_s",
        )},
    }


def _write(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.skipif(os.getenv("ENERGY5G_STEP11") != "1", reason="opt-in six-episode diagnosis")
def test_indoor_step11_handover_diagnosis(indoor_configs, all_on):
    started = perf_counter()
    assert _longest_run(np.array([True, True, False, True, True, True])) == 3
    assert _longest_run(np.zeros(25, dtype=bool)) == 0
    OUT.mkdir(parents=True, exist_ok=True)
    episodes, rows = [], []
    pairs = list(product(CONFIGS, (0, 1, 2)))
    for config, seed in pairs:
        cfg = replace(
            indoor_configs["train"], sinr_min_db=CONFIGS[config], load_profile_ratios=(1.0,),
            rlf_in_sync_offset_db=2, rlf_n310=1, rlf_n311=1, design_peak_prb_ratio=0.75,
        )
        ep, events = _episode(cfg, {"config": config, "seed": seed}, all_on(cfg))
        episodes.append(ep)
        rows.extend(events)
        print(
            f"STEP11 {config}/{seed}: {ep['kpi_drop_a']} (a), {ep['kpi_drop_b']} (b), "
            f"{ep['runtime_s']:.2f}s", flush=True,
        )
    _write("drops_a.csv", [row for row in rows if row["kind"] == "a"])
    _write("drops_b.csv", [row for row in rows if row["kind"] == "b"])
    summaries = []
    for config, seed in [*pairs, *((c, "all") for c in CONFIGS), ("all", "all")]:
        selected = [ep for ep in episodes if config in ("all", ep["config"])
                    and seed in ("all", ep["seed"])]
        selected_rows = [row for row in rows if config in ("all", row["config"])
                         and seed in ("all", row["seed"])]
        summaries.append(_summary({"config": config, "seed": seed}, selected, selected_rows))
    _write("summary_b.csv", summaries)
    print(f"STEP11 completed in {perf_counter() - started:.2f}s", flush=True)
