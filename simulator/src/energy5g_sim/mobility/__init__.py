"""Indoor UE placement and straight-line movement with wall reflection."""

import numpy as np
from numpy.random import Generator
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.scenario.config import ScenarioConfig


def place_ues(
    cfg: ScenarioConfig,
    rng_pos: Generator,
    rng_heading: Generator,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    n_cells = cfg.layout_rows * cfg.layout_sites_per_row * cfg.cells_per_site
    n_ue = cfg.n_ue_per_trxp * n_cells
    x = rng_pos.uniform(0.0, cfg.room_size_m[0], size=n_ue)
    y = rng_pos.uniform(0.0, cfg.room_size_m[1], size=n_ue)
    heading = rng_heading.uniform(0.0, 2.0 * np.pi, size=n_ue)
    pos = np.column_stack((x, y, np.full(n_ue, cfg.ue_group_h_ut_m[0], dtype=np.float64)))
    return pos.astype(np.float64, copy=False), heading.astype(np.float64, copy=False)


def move_ues(
    cfg: ScenarioConfig,
    pos_m: ArrayLike,
    heading_rad: ArrayLike,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    pos = np.asarray(pos_m, dtype=np.float64).copy()
    heading = np.asarray(heading_rad, dtype=np.float64).copy()
    if pos.ndim != 2 or pos.shape[1] != 3 or heading.shape != (pos.shape[0],):
        raise ValueError("pos_m must be (M, 3) and heading_rad must be (M,)")

    distance = cfg.ue_group_speed_kmh[0] / 3.6 * cfg.physics_step_s
    pos[:, 0] += distance * np.cos(heading)
    pos[:, 1] += distance * np.sin(heading)
    width, height = cfg.room_size_m[:2]

    left = pos[:, 0] < 0.0
    right = pos[:, 0] > width
    pos[left, 0] = -pos[left, 0]
    pos[right, 0] = 2.0 * width - pos[right, 0]
    heading[left | right] = np.pi - heading[left | right]

    bottom = pos[:, 1] < 0.0
    top = pos[:, 1] > height
    pos[bottom, 1] = -pos[bottom, 1]
    pos[top, 1] = 2.0 * height - pos[top, 1]
    heading[bottom | top] = -heading[bottom | top]
    heading %= 2.0 * np.pi
    return pos, heading
