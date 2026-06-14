"""Mobility and UE state model for indoor hotspot simulations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class BaseStationLayout:
    """Static base station positions for one scenario."""

    positions_m: np.ndarray

    @property
    def num_cells(self) -> int:
        return int(self.positions_m.shape[0])


@dataclass(frozen=True)
class UserState:
    """UE positions and mobility state at one timestep."""

    positions_m: np.ndarray
    velocities_mps: np.ndarray
    headings_rad: np.ndarray
    active_count: int
    step: int

    @property
    def active_positions_m(self) -> np.ndarray:
        return self.positions_m[: self.active_count]

    @property
    def active_velocities_mps(self) -> np.ndarray:
        return self.velocities_mps[: self.active_count]


class MobilityModel:
    """Random-walk UE mobility model with indoor boundary clipping."""

    def __init__(self, scenario_config: Any, seed: int | None = None) -> None:
        self.scenario_config = scenario_config
        self.seed = seed if seed is not None else self._get("seed", 42)
        self.rng = np.random.default_rng(self.seed)

        self.length_m = float(self._get("length_m", self._get("L", 120.0)))
        self.width_m = float(self._get("width_m", self._get("W", 50.0)))
        self.num_ues = int(self._get("num_ues", self._get("numUEs", 120)))
        self.time_step_s = float(self._get("time_step_s", self._get("timeStep", 1.0)))
        self.default_speed_mps = float(
            self._get("ue_speed_mps", self._get("ueSpeed", 3.0) / 3.6)
        )

        self.layout = self._create_layout()
        self._positions_m = np.empty((0, 2), dtype=np.float32)
        self._velocities_mps = np.empty(0, dtype=np.float32)
        self._headings_rad = np.empty(0, dtype=np.float32)
        self._step = 0

    def reset(self, active_count: int | None = None, seed: int | None = None) -> UserState:
        """Initialize UE positions for a new episode."""

        if seed is not None:
            self.rng = np.random.default_rng(seed)

        self._positions_m = np.column_stack(
            (
                self.rng.uniform(0.0, self.length_m, self.num_ues),
                self.rng.uniform(0.0, self.width_m, self.num_ues),
            )
        ).astype(np.float32)
        self._velocities_mps = self.rng.normal(
            self.default_speed_mps, 0.10, self.num_ues
        ).clip(0.0, None).astype(np.float32)
        self._headings_rad = self.rng.uniform(0.0, 2.0 * np.pi, self.num_ues).astype(
            np.float32
        )
        self._step = 0

        resolved_active_count = self.num_ues if active_count is None else active_count
        return self.current_state(resolved_active_count)

    def step(self, active_count: int, mobility_event: str = "normal") -> UserState:
        """Advance all known UEs by one random-walk step."""

        if len(self._positions_m) == 0:
            self.reset(active_count=active_count)

        turn_std = self._turn_std_for_event(mobility_event)
        self._headings_rad += self.rng.normal(0.0, turn_std, self.num_ues).astype(np.float32)

        dx = self._velocities_mps * np.cos(self._headings_rad) * self.time_step_s
        dy = self._velocities_mps * np.sin(self._headings_rad) * self.time_step_s
        self._positions_m[:, 0] = np.clip(self._positions_m[:, 0] + dx, 0.0, self.length_m)
        self._positions_m[:, 1] = np.clip(self._positions_m[:, 1] + dy, 0.0, self.width_m)

        self._step += 1
        return self.current_state(active_count)

    def current_state(self, active_count: int) -> UserState:
        """Return a snapshot with the requested number of active UEs."""

        clipped_active_count = int(np.clip(active_count, 0, self.num_ues))
        return UserState(
            positions_m=self._positions_m.copy(),
            velocities_mps=self._velocities_mps.copy(),
            headings_rad=self._headings_rad.copy(),
            active_count=clipped_active_count,
            step=self._step,
        )

    def _create_layout(self) -> BaseStationLayout:
        num_cells = int(
            self._get(
                "num_cells",
                self._get("numSites", 12) * self._get("numSectors", 1),
            )
        )
        columns = int(np.ceil(np.sqrt(num_cells * self.length_m / self.width_m)))
        rows = int(np.ceil(num_cells / columns))

        xs = np.linspace(
            self.length_m / (columns + 1),
            self.length_m * columns / (columns + 1),
            columns,
        )
        ys = np.linspace(
            self.width_m / (rows + 1),
            self.width_m * rows / (rows + 1),
            rows,
        )
        grid = np.array([(x, y) for y in ys for x in xs], dtype=np.float32)
        return BaseStationLayout(positions_m=grid[:num_cells])

    @staticmethod
    def _turn_std_for_event(mobility_event: str) -> float:
        if mobility_event in {"crowd_surge", "traffic_spike"}:
            return 0.60
        if mobility_event in {"busy_period", "normal_busy"}:
            return 0.35
        return 0.20

    def _get(self, name: str, default: Any) -> Any:
        if isinstance(self.scenario_config, dict):
            return self.scenario_config.get(name, default)
        return getattr(self.scenario_config, name, default)
