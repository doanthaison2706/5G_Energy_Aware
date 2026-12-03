"""Cell initialization, control, CPU, power, and wake countdown."""

from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from energy5g_sim.scenario.config import ScenarioConfig
from energy5g_sim.state import CellState, Mode


class ControlLike(Protocol):
    sleep: NDArray[np.bool_]
    tx_dbm: NDArray[np.float64]


def init_cells(cfg: ScenarioConfig) -> CellState:
    n_cell = cfg.layout_rows * cfg.layout_sites_per_row * cfg.cells_per_site
    mode = np.full(n_cell, Mode.on, dtype=np.int8)
    tx_dbm = np.full(n_cell, cfg.layer_tx_max_dbm[0], dtype=np.float64)
    return CellState(
        pos_m=np.zeros((n_cell, 3), dtype=np.float64),
        mode=mode,
        tx_dbm=tx_dbm,
        wake_left_step=np.zeros(n_cell, dtype=np.int32),
        u_ratio=np.zeros(n_cell, dtype=np.float64),
        u_prev_ratio=np.zeros(n_cell, dtype=np.float64),
        n_ue=np.zeros(n_cell, dtype=np.int32),
        cpu_pct=np.full(n_cell, np.nan, dtype=np.float64),
        p_w=power(mode, tx_dbm, cfg),
    )


def apply_control(
    control: ControlLike,
    cell: CellState,
    cfg: ScenarioConfig,
    step: int,
) -> tuple[NDArray[np.bool_], list[dict]]:
    newly_sleeping = np.zeros(cell.mode.size, dtype=np.bool_)
    events: list[dict] = []
    time_s = float(step * cfg.physics_step_s)
    for cell_id, sleep in enumerate(control.sleep):
        old_mode = Mode(int(cell.mode[cell_id]))
        if sleep:
            if old_mode != Mode.sleep:
                cell.mode[cell_id] = Mode.sleep
                cell.wake_left_step[cell_id] = 0
                newly_sleeping[cell_id] = True
                events.append(
                    {
                        "step": int(step),
                        "t_s": time_s,
                        "ev": "cell_mode",
                        "cell": cell_id,
                        "from": old_mode.name,
                        "to": Mode.sleep.name,
                    }
                )
        elif old_mode == Mode.sleep:
            wake_steps = round(cfg.t_wake_s / cfg.physics_step_s)
            new_mode = Mode.on if wake_steps == 0 else Mode.waking
            cell.mode[cell_id] = new_mode
            cell.wake_left_step[cell_id] = wake_steps
            events.append(
                {
                    "step": int(step),
                    "t_s": time_s,
                    "ev": "cell_mode",
                    "cell": cell_id,
                    "from": Mode.sleep.name,
                    "to": new_mode.name,
                }
            )

    tx_min = cfg.layer_tx_max_dbm[0] - cfg.layer_tx_dynamic_range_db[0]
    tx_max = cfg.layer_tx_max_dbm[0]
    requested = np.asarray(control.tx_dbm, dtype=np.float64)
    applied = np.clip(requested, tx_min, tx_max)
    cell.tx_dbm[:] = applied
    for cell_id in np.flatnonzero(requested != applied):
        events.append(
            {
                "step": int(step),
                "t_s": time_s,
                "ev": "clip",
                "cell": int(cell_id),
                "requested_dbm": float(requested[cell_id]),
                "applied_dbm": float(applied[cell_id]),
            }
        )
    return newly_sleeping, events


def cpu(
    u_ratio: NDArray[np.float64],
    n_ue: NDArray[np.int32],
    mode: NDArray[np.int8],
    cfg: ScenarioConfig,
) -> NDArray[np.float64]:
    result = np.full(mode.shape, np.nan, dtype=np.float64)
    on = mode == Mode.on
    idle = cfg.cpu_idle_pct
    design = cfg.cpu_design_pct
    load = (
        cfg.cpu_prb_weight * u_ratio[on] / cfg.design_peak_prb_ratio
        + (1.0 - cfg.cpu_prb_weight) * n_ue[on] / cfg.design_ue_per_trxp
    )
    result[on] = idle + (design - idle) * load
    return result


def power(
    mode: NDArray[np.int8],
    tx_dbm: NDArray[np.float64],
    cfg: ScenarioConfig,
) -> NDArray[np.float64]:
    tx_w = np.power(10.0, (tx_dbm - 30.0) / 10.0)
    on_w = cfg.layer_n_trx[0] * cfg.layer_p0_w_per_trx[0] + cfg.layer_power_slope[0] * tx_w
    sleep_w = cfg.layer_n_trx[0] * cfg.layer_p_sleep_w_per_trx[0]
    return np.where(mode == Mode.sleep, sleep_w, on_w).astype(np.float64, copy=False)


def tick_wake(cell: CellState, cfg: ScenarioConfig, step: int) -> list[dict]:
    waking = np.flatnonzero(cell.mode == Mode.waking)
    cell.wake_left_step[waking] -= 1
    ready = waking[cell.wake_left_step[waking] <= 0]
    cell.mode[ready] = Mode.on
    cell.wake_left_step[ready] = 0
    time_s = float(step * cfg.physics_step_s)
    return [
        {
            "step": int(step),
            "t_s": time_s,
            "ev": "cell_mode",
            "cell": int(cell_id),
            "from": Mode.waking.name,
            "to": Mode.on.name,
        }
        for cell_id in ready
    ]
