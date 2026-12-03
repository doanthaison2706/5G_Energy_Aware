"""R-3.7 state array declarations; this module has no simulator dependencies."""

from dataclasses import dataclass
from enum import IntEnum

import numpy as np
from numpy.typing import NDArray

F64Array = NDArray[np.float64]
I8Array = NDArray[np.int8]
I32Array = NDArray[np.int32]


class Mode(IntEnum):
    sleep = 0
    waking = 1
    on = 2


@dataclass
class CellState:
    """Cell arrays: N is the number of cells; all floats are float64.

    ``tx_dbm`` stores the clipped request and is updated in every mode,
    including sleep and waking; control application is implemented elsewhere.
    """

    pos_m: F64Array  # (N, 3)
    mode: I8Array  # (N,)
    tx_dbm: F64Array  # (N,)
    wake_left_step: I32Array  # (N,)
    u_ratio: F64Array  # (N,)
    u_prev_ratio: F64Array  # (N,)
    n_ue: I32Array  # (N,)
    cpu_pct: F64Array  # (N,)
    p_w: F64Array  # (N,)


@dataclass
class UEState:
    """UE arrays: M is the number of UEs; all floats are float64."""

    pos_m: F64Array  # (M, 3)
    heading_rad: F64Array  # (M,)
    serving: I32Array  # (M,)
    rsrp_dbm: F64Array  # (M, N)
    sinr_db: F64Array  # (M,)
    sinr_hist_db: F64Array  # (M, W_out)
    hist_len: I32Array  # (M,)
    ttt_cnt: I32Array  # (M, N)
    n310_cnt: I32Array  # (M,)
    n311_cnt: I32Array  # (M,)
    t310_step: I32Array  # (M,)
    demand_bps: F64Array  # (M,)
    served_bps: F64Array  # (M,)
    backlog_bit: F64Array  # (M,)
    prb_alloc: F64Array  # (M,)
    latency_ms: F64Array  # (M,)
