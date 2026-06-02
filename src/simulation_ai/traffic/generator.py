"""Pre-generated traffic time-series for simulator episodes.

The generator intentionally creates the whole episode up front. The 5G
environment reads the current step from this fixed series, while an Oracle
Forecast module can read t+1..t+H from the same series without generating new
traffic during env.step().
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class TrafficSnapshot:
    """Traffic values at one simulator timestep."""

    step: int
    traffic_load: float
    ue_count: int
    traffic_demand_bps: float
    mobility_event: str


@dataclass(frozen=True)
class TrafficSeries:
    """Pre-generated traffic arrays for a full episode."""

    traffic_load: np.ndarray
    ue_count: np.ndarray
    traffic_demand_bps: np.ndarray
    mobility_events: tuple[str, ...]
    time_step_s: float

    def __post_init__(self) -> None:
        length = len(self.traffic_load)
        if not (
            len(self.ue_count)
            == len(self.traffic_demand_bps)
            == len(self.mobility_events)
            == length
        ):
            raise ValueError("All traffic series fields must have the same length")

    @property
    def episode_steps(self) -> int:
        return len(self.traffic_load)

    def get_step(self, step: int) -> TrafficSnapshot:
        """Return traffic values at a timestep, clipped to the episode range."""

        index = int(np.clip(step, 0, self.episode_steps - 1))
        return TrafficSnapshot(
            step=index,
            traffic_load=float(self.traffic_load[index]),
            ue_count=int(self.ue_count[index]),
            traffic_demand_bps=float(self.traffic_demand_bps[index]),
            mobility_event=self.mobility_events[index],
        )

    def future_load_window(self, step: int, horizon: int, pad_last: bool = True) -> np.ndarray:
        """Return traffic_load[t+1:t+1+horizon] for Oracle Forecast."""

        if horizon <= 0:
            return np.empty(0, dtype=np.float32)

        start = step + 1
        end = start + horizon
        window = self.traffic_load[start:end]
        if pad_last and len(window) < horizon:
            last_value = self.traffic_load[-1] if len(self.traffic_load) else 0.0
            padding = np.full(horizon - len(window), last_value, dtype=np.float32)
            window = np.concatenate([window.astype(np.float32), padding])
        return window.astype(np.float32)


class TrafficGenerator:
    """Generate scenario-aware traffic arrays for one episode."""

    def __init__(
        self,
        scenario_config: Any,
        network_config: Any | None = None,
        seed: int | None = None,
    ) -> None:
        self.scenario_config = scenario_config
        self.network_config = network_config
        self.seed = seed if seed is not None else self._get("seed", 42)
        self.rng = np.random.default_rng(self.seed)

    def generate_episode(self, seed: int | None = None) -> TrafficSeries:
        """Generate all traffic data for a complete episode."""

        if seed is not None:
            self.rng = np.random.default_rng(seed)

        episode_steps = int(self._get("episode_steps", self._get("simTime", 300)))
        time_step_s = float(self._get("time_step_s", self._get("timeStep", 1.0)))
        num_ues = int(self._get("num_ues", self._get("numUEs", 120)))
        scenario_id = str(
            self._get(
                "scenario_id",
                self._get("deploymentScenario", self._get("scenario", "indoor_hotspot")),
            )
        )

        if scenario_id == "indoor_hotspot":
            traffic_load = self._indoor_hotspot_load(episode_steps)
            mobility_events = self._indoor_hotspot_events(traffic_load)
        else:
            traffic_load = self._generic_load(episode_steps)
            mobility_events = self._generic_events(traffic_load)

        ue_count = self._generate_ue_count(traffic_load, num_ues)
        demand_per_ue_bps = float(
            self._get_network("traffic_demand_per_ue_bps", self._get("trafficDemandPerUE", 5e6))
        )
        traffic_demand_bps = ue_count.astype(np.float32) * demand_per_ue_bps * traffic_load

        return TrafficSeries(
            traffic_load=traffic_load.astype(np.float32),
            ue_count=ue_count.astype(np.int32),
            traffic_demand_bps=traffic_demand_bps.astype(np.float32),
            mobility_events=tuple(mobility_events),
            time_step_s=time_step_s,
        )

    def _indoor_hotspot_load(self, episode_steps: int) -> np.ndarray:
        """Indoor hotspot traffic with smooth cycles, noise, and short bursts."""

        x = np.linspace(0.0, 1.0, episode_steps, endpoint=False)

        base = 0.30
        daily_cycle = 0.18 * (np.sin(2.0 * np.pi * (x - 0.20)) + 1.0) / 2.0
        lunch_peak = 0.26 * np.exp(-0.5 * ((x - 0.45) / 0.08) ** 2)
        evening_peak = 0.34 * np.exp(-0.5 * ((x - 0.75) / 0.10) ** 2)
        noise = self.rng.normal(0.0, 0.035, episode_steps)
        burst = self._random_bursts(episode_steps, max_bursts=3)

        peak_multiplier = float(
            self._get_network("peak_hour_multiplier", self._get("peakHourMultiplier", 1.5))
        )
        load = (base + daily_cycle + lunch_peak + evening_peak + burst + noise)
        load *= max(0.1, peak_multiplier) / 1.5
        return np.clip(load, 0.05, 1.0)

    def _generic_load(self, episode_steps: int) -> np.ndarray:
        x = np.linspace(0.0, 1.0, episode_steps, endpoint=False)
        load = 0.35 + 0.25 * (np.sin(2.0 * np.pi * x) + 1.0) / 2.0
        load += self._random_bursts(episode_steps, max_bursts=2)
        load += self.rng.normal(0.0, 0.04, episode_steps)
        return np.clip(load, 0.05, 1.0)

    def _random_bursts(self, episode_steps: int, max_bursts: int) -> np.ndarray:
        burst = np.zeros(episode_steps, dtype=np.float32)
        if episode_steps <= 0:
            return burst

        burst_count = int(self.rng.integers(1, max_bursts + 1))
        for _ in range(burst_count):
            center = int(self.rng.integers(0, episode_steps))
            width = max(2, int(self.rng.integers(episode_steps // 30 + 1, episode_steps // 12 + 2)))
            amplitude = float(self.rng.uniform(0.08, 0.22))
            indices = np.arange(episode_steps)
            burst += amplitude * np.exp(-0.5 * ((indices - center) / width) ** 2)
        return burst

    def _generate_ue_count(self, traffic_load: np.ndarray, max_ues: int) -> np.ndarray:
        min_active_ues = max(1, int(0.15 * max_ues))
        expected = min_active_ues + traffic_load * (max_ues - min_active_ues)
        sampled = self.rng.poisson(expected)
        return np.clip(sampled, 1, max_ues)

    def _indoor_hotspot_events(self, traffic_load: np.ndarray) -> list[str]:
        return [
            self._event_label(load, high_label="crowd_surge", medium_label="busy_period")
            for load in traffic_load
        ]

    def _generic_events(self, traffic_load: np.ndarray) -> list[str]:
        return [
            self._event_label(load, high_label="traffic_spike", medium_label="normal_busy")
            for load in traffic_load
        ]

    @staticmethod
    def _event_label(load: float, high_label: str, medium_label: str) -> str:
        if load >= 0.75:
            return high_label
        if load >= 0.50:
            return medium_label
        return "normal"

    def _get(self, name: str, default: Any) -> Any:
        if isinstance(self.scenario_config, dict):
            return self.scenario_config.get(name, default)
        return getattr(self.scenario_config, name, default)

    def _get_network(self, name: str, default: Any) -> Any:
        if self.network_config is None:
            return default
        if isinstance(self.network_config, dict):
            return self.network_config.get(name, default)
        return getattr(self.network_config, name, default)

