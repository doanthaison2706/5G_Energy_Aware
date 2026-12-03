from pathlib import Path

import numpy as np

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
    history_db=0.0,
    hist_len=None,
    newly_sleeping=None,
    ue_ids=None,
    step=1,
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
        newly_sleeping,
        CFG,
        sinr_hist_db=np.full((n_ue, 10), history_db, dtype=np.float64),
        hist_len=np.zeros(n_ue, dtype=np.int32) if hist_len is None else hist_len,
        ue_ids=ue_ids,
        step=step,
    )


def test_T_FSM_01_r43_row_01_forced_drop_c_without_target():
    result = _run([[np.nan]], [[np.nan]], [0], mode=[Mode.sleep])
    assert result.serving[0] == -1
    assert result.events[-1]["ev"] == "drop"
    assert result.events[-1]["kind"] == "c"


def test_T_BKL_01_connectivity_preserves_backlog_on_handover_and_clears_on_drop():
    handover = _run(
        [[np.nan, -90.0]], [[np.nan, -5.0]], [0],
        mode=[Mode.sleep, Mode.on], backlog_bit=[123.0],
    )
    assert (handover.serving[0], handover.backlog_bit[0]) == (1, 123.0)
    dropped = _run(
        [[np.nan, np.nan]], [[np.nan, np.nan]], handover.serving,
        mode=[Mode.sleep, Mode.sleep], backlog_bit=handover.backlog_bit,
    )
    assert (dropped.serving[0], dropped.backlog_bit[0]) == (-1, 0.0)


def test_T_FSM_01_r43_row_02_forced_handover_success_resets_state():
    result = _run(
        [[np.nan, -90.0]],
        [[np.nan, -8.0]],
        [0],
        mode=[Mode.sleep, Mode.on],
        n310_cnt=[2],
        n311_cnt=[1],
        t310_step=[5],
        ttt_cnt=[[4, 2]],
        history_db=-9.0,
        hist_len=[10],
    )
    assert result.serving[0] == 1
    assert result.n310_cnt[0] == result.n311_cnt[0] == 0
    assert result.t310_step[0] == -1
    assert result.hist_len[0] == 0
    assert result.ttt_cnt[0].tolist() == [-1, -1]
    assert result.events[0]["ev"] == "handover"
    assert result.events[0]["forced"] is True
    assert result.events[0]["ok"] is True


def test_T_FSM_01_r43_row_03_forced_handover_failure_drops_b():
    result = _run(
        [[np.nan, -90.0]],
        [[np.nan, -9.0]],
        [0],
        mode=[Mode.sleep, Mode.on],
    )
    assert result.serving[0] == -1
    assert [event["ev"] for event in result.events] == ["handover", "drop"]
    assert result.events[-1]["kind"] == "b"


def test_T_FSM_01_r43_row_04_out_of_sync_starts_t310():
    result = _run([[-80.0]], [[-9.0]], [0], history_db=-9.0, hist_len=[10])
    assert result.n310_cnt[0] == 1
    assert result.n311_cnt[0] == 0
    assert result.t310_step[0] == 0
    assert result.events == [
        {"step": 1, "t_s": CFG.physics_step_s, "ev": "rlf", "ue": 0, "cell": 0, "phase": "start"}
    ]


def test_T_FSM_01_r43_row_05_in_sync_stops_t310():
    result = _run(
        [[-80.0]], [[-6.0]], [0], n310_cnt=[3], n311_cnt=[0], t310_step=[10],
        history_db=-6.0, hist_len=[10],
    )
    assert result.n310_cnt[0] == 0
    assert result.n311_cnt[0] == 0
    assert result.t310_step[0] == -1
    assert result.events[0]["phase"] == "stop"


def test_T_FSM_01_r43_row_06_in_hysteresis_band_holds_rlf_counters():
    result = _run(
        [[-80.0]], [[-8.0]], [0], n310_cnt=[2], n311_cnt=[4], t310_step=[8],
        history_db=-8.0, hist_len=[10],
    )
    assert result.n310_cnt[0] == 2
    assert result.n311_cnt[0] == 4
    assert result.t310_step[0] == 9


def test_T_FSM_01_r43_row_07_t310_expiry_drops_a():
    result = _run([[-80.0]], [[-5.0]], [0], t310_step=[24], backlog_bit=[123.0])
    assert result.serving[0] == -1
    assert result.backlog_bit[0] == 0.0
    assert [event.get("phase") for event in result.events] == ["expire", None]
    assert result.events[-1]["kind"] == "a"


def test_T_FSM_01_r43_row_08_ttt_handover_succeeds_at_threshold():
    result = _run(
        [[-80.0, -75.0]],
        [[-5.0, -8.0]],
        [0],
        ttt_cnt=[[-1, 7]],
    )
    assert result.serving[0] == 1
    assert result.events[0]["ev"] == "handover"
    assert result.events[0]["ok"] is True


def test_T_FSM_01_r43_row_09_ttt_handover_failure_drops_b():
    result = _run(
        [[-80.0, -75.0]],
        [[-5.0, -9.0]],
        [0],
        ttt_cnt=[[-1, 7]],
    )
    assert result.serving[0] == -1
    assert result.events[-1]["kind"] == "b"


def test_T_FSM_01_r43_row_10_none_attaches_to_best_cell():
    result = _run([[-90.0, -80.0]], [[-5.0, -5.0]], [-1])
    assert result.serving[0] == 1


def test_T_FSM_01_r43_row_11_none_stays_unconnected_below_threshold():
    result = _run([[-130.0]], [[-5.0]], [-1], backlog_bit=[12.0])
    assert result.serving[0] == -1
    assert result.backlog_bit[0] == 0.0
    assert result.events == []


def test_T_FSM_01_state_is_order_independent_after_sorting_ue_ids():
    rsrp = np.array([[-80.0, -90.0], [-80.0, -90.0], [-100.0, np.nan]])
    sinr = np.array([[-9.0, np.nan], [-5.0, np.nan], [-5.0, np.nan]])
    serving = np.array([0, -1, 1], dtype=np.int32)
    ue_ids = np.array([7, 3, 9], dtype=np.int32)
    hist_len = np.array([10, 0, 10], dtype=np.int32)
    original = _run(
        rsrp, sinr, serving, mode=[Mode.on, Mode.sleep], ue_ids=ue_ids,
        history_db=-9.0, hist_len=hist_len,
    )

    order = np.array([2, 0, 1])
    shuffled = _run(
        rsrp[order],
        sinr[order],
        serving[order],
        mode=[Mode.on, Mode.sleep],
        ue_ids=ue_ids[order],
        history_db=-9.0,
        hist_len=hist_len[order],
    )
    inverse = np.argsort(order)
    np.testing.assert_array_equal(shuffled.serving[inverse], original.serving)
    np.testing.assert_array_equal(shuffled.n310_cnt[inverse], original.n310_cnt)
    np.testing.assert_array_equal(shuffled.hist_len[inverse], original.hist_len)
    np.testing.assert_array_equal(shuffled.sinr_hist_db[inverse], original.sinr_hist_db)
    assert shuffled.events == original.events


def test_T_CON_01_tie_uses_lowest_cell_id_and_drop_c_reattaches_next_step():
    result = _run([[-80.0, -80.0, -90.0]], [[-5.0, -5.0, -5.0]], [-1])
    assert result.serving[0] == 0

    dropped = _run(
        [[np.nan, -130.0]], [[np.nan, -5.0]], [0], mode=[Mode.sleep, Mode.on]
    )
    assert dropped.serving[0] == -1
    reattached = _run([[-100.0]], [[-7.0]], dropped.serving, step=2)
    assert reattached.serving[0] == 0


def test_T_CON_02_ttt_is_independent_for_each_neighbor():
    result = _run(
        [[-80.0, -75.0, -80.0]],
        [[-5.0, -5.0, -5.0]],
        [0],
    )
    assert result.ttt_cnt[0].tolist() == [-1, 0, -1]


def test_T_CON_05_cell_loss_precedes_rlf_expiry_and_a3_candidate():
    result = _run(
        [[-140.0, -130.0]],
        [[np.nan, -7.0]],
        [0],
        mode=[Mode.sleep, Mode.on],
        t310_step=[24],
        ttt_cnt=[[-1, 7]],
        newly_sleeping=[True, False],
    )
    assert result.serving[0] == -1
    assert [event["ev"] for event in result.events] == ["drop"]
    assert result.events[0]["kind"] == "c"
