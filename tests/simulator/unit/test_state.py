from typing import get_type_hints

from energy5g_sim.state import CellState, F64Array, I8Array, I32Array, Mode, UEState


def test_T_TYPE_01_state_array_names_and_dtypes_match_r37():
    assert [(member.name, member.value) for member in Mode] == [
        ("sleep", 0),
        ("waking", 1),
        ("on", 2),
    ]
    assert get_type_hints(CellState) == {
        "pos_m": F64Array,
        "mode": I8Array,
        "tx_dbm": F64Array,
        "wake_left_step": I32Array,
        "u_ratio": F64Array,
        "u_prev_ratio": F64Array,
        "n_ue": I32Array,
        "cpu_pct": F64Array,
        "p_w": F64Array,
    }
    assert get_type_hints(UEState) == {
        "pos_m": F64Array,
        "heading_rad": F64Array,
        "serving": I32Array,
        "rsrp_dbm": F64Array,
        "sinr_db": F64Array,
        "sinr_hist_db": F64Array,
        "hist_len": I32Array,
        "ttt_cnt": I32Array,
        "n310_cnt": I32Array,
        "n311_cnt": I32Array,
        "t310_step": I32Array,
        "demand_bps": F64Array,
        "served_bps": F64Array,
        "backlog_bit": F64Array,
        "prb_alloc": F64Array,
        "latency_ms": F64Array,
    }
