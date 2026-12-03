from dataclasses import replace
from math import log10
from pathlib import Path

import numpy as np
import pytest

from energy5g_sim import load
from energy5g_sim.connectivity import connection_step
from energy5g_sim.state import Mode

ROOT = Path(__file__).resolve().parents[3]
CFG = load(ROOT / "configs" / "scenarios" / "indoor_train.json")


def _run(
    rsrp_dbm,
    sinr_db,
    serving,
    *,
    mode=None,
    ttt_cnt=None,
    n310_cnt=None,
    n311_cnt=None,
    t310_step=None,
    backlog_bit=None,
    sinr_hist_db=None,
    hist_len=None,
    step=1,
    cfg=CFG,
):
    rsrp = np.asarray(rsrp_dbm, dtype=np.float64)
    sinr = np.asarray(sinr_db, dtype=np.float64)
    n_ue, n_cell = rsrp.shape
    return connection_step(
        rsrp,
        sinr,
        serving,
        np.full((n_ue, n_cell), -1, dtype=np.int32) if ttt_cnt is None else ttt_cnt,
        np.zeros(n_ue, dtype=np.int32) if n310_cnt is None else n310_cnt,
        np.zeros(n_ue, dtype=np.int32) if n311_cnt is None else n311_cnt,
        np.full(n_ue, -1, dtype=np.int32) if t310_step is None else t310_step,
        np.zeros(n_ue, dtype=np.float64) if backlog_bit is None else backlog_bit,
        np.full(n_cell, Mode.on, dtype=np.int8) if mode is None else mode,
        np.zeros(n_cell, dtype=np.bool_),
        cfg,
        sinr_hist_db=(
            np.zeros((n_ue, round(0.4 / cfg.physics_step_s)), dtype=np.float64)
            if sinr_hist_db is None else sinr_hist_db
        ),
        hist_len=np.zeros(n_ue, dtype=np.int32) if hist_len is None else hist_len,
        step=step,
    )


def test_T_CON_02_vd6_ttt_and_handover_selection():
    def simulate_b_values(values, extra_neighbor=None, target_sinr=-8.0):
        state = None
        events = []
        for step, value in enumerate(values, 1):
            rsrp = [-80.0, value]
            sinr = [-5.0, target_sinr]
            if extra_neighbor is not None:
                rsrp.append(extra_neighbor)
                sinr.append(-8.0)
            result = _run(
                [rsrp],
                [sinr],
                [0] if state is None else state.serving,
                ttt_cnt=None if state is None else state.ttt_cnt,
                n310_cnt=None if state is None else state.n310_cnt,
                n311_cnt=None if state is None else state.n311_cnt,
                t310_step=None if state is None else state.t310_step,
                backlog_bit=None if state is None else state.backlog_bit,
                sinr_hist_db=None if state is None else state.sinr_hist_db,
                hist_len=None if state is None else state.hist_len,
                mode=np.full(len(rsrp), Mode.on, dtype=np.int8),
                step=step,
            )
            state = result
            events.extend(result.events)
            if result.serving[0] != 0:
                break
        return state, events

    state_a, events_a = simulate_b_values([-75.0] * 9)
    assert state_a.serving[0] == 1
    assert events_a[-1]["step"] == 9
    assert state_a.hist_len[0] == 0

    state_b, events_b = simulate_b_values([-75.0] * 3 + [-77.0] * 2 + [-82.0] + [-75.0] * 9)
    assert state_b.serving[0] == 1
    assert events_b[-1]["step"] == 15

    state_c, events_c = simulate_b_values([-75.0] * 3 + [-77.0] * 2 + [-75.0] * 4)
    assert state_c.serving[0] == 1
    assert events_c[-1]["step"] == 9

    tied, tied_events = simulate_b_values([-75.0] * 9, extra_neighbor=-75.0)
    assert tied.serving[0] == 1
    assert tied_events[-1]["to"] == 1

    failed, failed_events = simulate_b_values([-75.0] * 9, target_sinr=-9.0)
    assert failed.serving[0] == -1
    assert failed_events[-1]["kind"] == "b"


def _rlf_trace(values, cfg=CFG, *, rsrp=-100.0, initial_serving=0):
    states = []
    for step, value in enumerate(values, 1):
        previous = states[-1] if states else None
        state_args = {} if previous is None else {
            name: getattr(previous, name) for name in (
                "ttt_cnt", "n310_cnt", "n311_cnt", "t310_step",
                "backlog_bit", "sinr_hist_db", "hist_len",
            )
        }
        states.append(_run(
            [[rsrp]], [[value]], [initial_serving] if previous is None else previous.serving,
            step=step, cfg=cfg, **state_args,
        ))
    return states


@pytest.mark.parametrize(("dt", "values", "phases", "out_steps", "drop_step"), [
    pytest.param(0.04, [-9.0] * 35, [(10, "start"), (35, "expire")],
                 range(10, 35), 35, id="a"),
    pytest.param(0.04, [-9.0] * 12 + [-5.0] * 8, [(10, "start"), (16, "stop")],
                 range(10, 15), None, id="b"),
    pytest.param(0.04, [-7.0] * 35, [], (), None, id="c"),
    pytest.param(0.04, [-9.0] * 12 + [-6.25] * 23, [(10, "start"), (35, "expire")],
                 range(10, 16), 35, id="d"),
    pytest.param(0.02, [-9.0] * 70, [(20, "start"), (70, "expire")],
                 range(20, 70, 2), 70, id="e"),
    pytest.param(0.025, [-9.0] * 56, [(16, "start"), (56, "expire")],
                 range(16, 56, 2), 56, id="f"),
])
def test_T_CON_03_vd7_rlf_t310_steps(dt, values, phases, out_steps, drop_step):
    states = _rlf_trace(values, replace(CFG, physics_step_s=dt))
    events = [event for state in states for event in state.events]
    assert [(e["step"], e["phase"]) for e in events if e["ev"] == "rlf"] == phases
    drops = [e for e in events if e["ev"] == "drop"]
    assert [(e["step"], e["kind"]) for e in drops] == (
        [] if drop_step is None else [(drop_step, "a")]
    )
    counts = [0, *(int(s.n310_cnt[0]) for s in states)]
    assert [s for s in range(1, len(counts)) if counts[s] > counts[s - 1]] == list(out_steps)
    assert states[-1].serving[0] == (-1 if drop_step else 0)
    if drop_step is not None:
        assert states[-1].hist_len[0] == 0
    if phases and phases[-1][1] == "stop":
        assert [s.t310_step[0] for s in states[13:16]] == [4, 5, -1]
        assert states[14].n310_cnt[0] == 5 and states[14].n311_cnt[0] == 0


def test_T_CON_03_in_sync_wins_when_both_windows_pass_at_expiry():
    result = _run(
        [[-100.0]], [[-5.0]], [0], t310_step=[24], step=10,
        sinr_hist_db=[[-13.0] * 5 + [-5.0] * 4 + [0.0]], hist_len=[9],
    )
    assert [e["phase"] for e in result.events] == ["stop"]
    assert result.serving[0] == 0 and result.t310_step[0] == -1


def test_T_CON_03_waits_for_global_indication_tick_after_attach():
    states = _rlf_trace([-9.0] * 18, replace(CFG, physics_step_s=0.025), initial_serving=-1)
    assert states[0].hist_len[0] == 0 and states[1].hist_len[0] == 1
    assert states[16].hist_len[0] == 16 and not states[16].events
    assert [(e["step"], e["phase"]) for e in states[17].events] == [(18, "start")]


def test_T_CON_04_vd8_forced_handover_and_drop_cases():
    success = _run(
        [[-80.0, -90.0, -95.0]],
        [[np.nan, -8.0, -5.0]],
        [0],
        mode=[Mode.sleep, Mode.on, Mode.on],
    )
    assert success.serving[0] == 1
    assert success.events[0]["forced"] is True
    assert success.events[0]["ok"] is True

    no_target = _run(
        [[-80.0, -130.0, -130.0]],
        [[np.nan, -5.0, -5.0]],
        [0],
        mode=[Mode.sleep, Mode.on, Mode.on],
    )
    assert no_target.events[-1]["kind"] == "c"

    failed = _run(
        [[-80.0, -90.0, -95.0]],
        [[np.nan, -9.0, -5.0]],
        [0],
        mode=[Mode.sleep, Mode.on, Mode.on],
    )
    assert failed.serving[0] == -1
    assert failed.events[-1]["kind"] == "b"

    t310 = _run(
        [[-80.0, -130.0]],
        [[np.nan, -5.0]],
        [0],
        mode=[Mode.sleep, Mode.on],
        t310_step=[10],
    )
    assert [event["ev"] for event in t310.events] == ["drop"]
    assert t310.events[0]["kind"] == "c"

    all_sleep = _run(
        np.full((3, 12), np.nan),
        np.full((3, 12), np.nan),
        [0, 1, 2],
        mode=np.full(12, Mode.sleep, dtype=np.int8),
    )
    assert all_sleep.serving.tolist() == [-1, -1, -1]
    assert sum(event["kind"] == "c" for event in all_sleep.events) == 3


def test_T_CON_01_vd7_a_reattaches_on_step_36():
    threshold = -174 + 10 * log10(CFG.scs_khz * 1000) + CFG.nf_db + CFG.sinr_min_db
    states = _rlf_trace([-9.0] * 37, rsrp=threshold)
    assert [s.serving[0] for s in states[33:37]] == [0, -1, 0, 0]
    assert [s.hist_len[0] for s in states[33:37]] == [10, 0, 0, 1]
    below = _run([[np.nextafter(threshold, -np.inf)]], [[-9.0]], [-1], step=36)
    assert below.serving[0] == -1
