"""Per-cell max-min-fair PRB scheduling."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.kernel.errors import CoreInvariantError
from energy5g_sim.state import Mode


@dataclass(frozen=True)
class ScheduleResult:
    n_prb: NDArray[np.float64]
    prb_alloc: NDArray[np.float64]
    served_bps: NDArray[np.float64]
    backlog_bit: NDArray[np.float64]
    u_ratio: NDArray[np.float64]
    latency_ms: NDArray[np.float64]


def schedule(
    serving: ArrayLike,
    mode: ArrayLike,
    demand_bps: ArrayLike,
    eta: ArrayLike,
    backlog_bit: ArrayLike,
    n_rb: int,
    scs_khz: float,
    physics_step_s: float,
    latency_base_ms: float,
    latency_cap_ms: float,
) -> ScheduleResult:
    """Schedule UEs by fixed water-filling, preserving backlog on handover."""
    serving_ids = np.asarray(serving, dtype=np.int32)
    cell_modes = np.asarray(mode)
    demand = np.asarray(demand_bps, dtype=np.float64)
    efficiencies = np.asarray(eta, dtype=np.float64)
    backlog = np.asarray(backlog_bit, dtype=np.float64)
    n_ue = serving_ids.size
    n_cell = cell_modes.size
    if serving_ids.ndim != 1 or cell_modes.ndim != 1:
        raise ValueError("serving and mode must be one-dimensional")
    if demand.shape != (n_ue,) or efficiencies.shape != (n_ue,) or backlog.shape != (n_ue,):
        raise ValueError("demand_bps, eta, and backlog_bit must match serving")
    if np.any((serving_ids < -1) | (serving_ids >= n_cell)):
        raise CoreInvariantError("serving references an invalid cell")
    if isinstance(n_rb, bool) or not isinstance(n_rb, (int, np.integer)) or n_rb <= 0:
        raise ValueError("n_rb must be a positive integer")
    if scs_khz <= 0 or physics_step_s <= 0 or latency_cap_ms <= 0:
        raise ValueError("bandwidth, time step, and latency cap must be positive")
    if np.any(demand < 0.0) or np.any(efficiencies < 0.0) or np.any(backlog < 0.0):
        raise ValueError("demand, spectral efficiency, and backlog must be non-negative")

    connected = serving_ids >= 0
    served_cell = np.zeros(n_ue, dtype=np.bool_)
    served_cell[connected] = cell_modes[serving_ids[connected]] == Mode.on
    demand_bits = demand * physics_step_s + backlog
    n_prb = np.zeros(n_ue, dtype=np.float64)
    positive_efficiency = served_cell & (efficiencies > 0.0)
    n_prb[positive_efficiency] = demand_bits[positive_efficiency] / (
        physics_step_s * efficiencies[positive_efficiency] * 12.0 * scs_khz * 1000.0
    )

    allocation = np.zeros(n_ue, dtype=np.float64)
    u_ratio = np.zeros(n_cell, dtype=np.float64)
    for cell_id in range(n_cell):
        if cell_modes[cell_id] != Mode.on:
            continue
        eligible = np.flatnonzero((serving_ids == cell_id) & (n_prb > 0.0))
        order = eligible[np.lexsort((eligible, n_prb[eligible]))]
        cap = np.float64(n_rb)
        count = order.size
        for ue_id in order:
            allocation[ue_id] = min(n_prb[ue_id], cap / count)
            cap -= allocation[ue_id]
            count -= 1

        total_allocated = np.sum(allocation[serving_ids == cell_id], dtype=np.float64)
        if total_allocated > n_rb + 1e-9:
            raise CoreInvariantError("PRB allocation exceeds n_rb")
        u_ratio[cell_id] = min(1.0, total_allocated / n_rb)

    served_bits = allocation * efficiencies * (12.0 * scs_khz * 1000.0) * physics_step_s
    served_bps = served_bits / physics_step_s
    updated_backlog = np.maximum(0.0, demand_bits - served_bits)
    updated_backlog[~served_cell] = 0.0
    latency_ms = np.full(n_ue, np.nan, dtype=np.float64)
    latency_ms[served_cell] = latency_cap_ms
    positive_service = served_cell & (served_bps > 0.0)
    latency_ms[positive_service] = np.minimum(
        latency_cap_ms,
        latency_base_ms + 1000.0 * updated_backlog[positive_service] / served_bps[positive_service],
    )

    return ScheduleResult(
        n_prb=n_prb,
        prb_alloc=allocation,
        served_bps=served_bps,
        backlog_bit=updated_backlog,
        u_ratio=u_ratio,
        latency_ms=latency_ms,
    )
