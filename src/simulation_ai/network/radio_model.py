"""Radio and network KPI model for the 5G simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from simulation_ai.mobility import BaseStationLayout, UserState


@dataclass(frozen=True)
class NetworkMetrics:
    """Aggregated network state used by the RL environment."""

    prb_usage: float
    cpu_usage: float
    rsrp_dbm: float
    sinr_linear: float
    latency_ms: float
    traffic_load: float
    drop_call_risk: float

    def as_state_vector(self) -> np.ndarray:
        return np.array(
            [
                self.prb_usage,
                self.cpu_usage,
                self.rsrp_dbm,
                self.sinr_linear,
                self.latency_ms,
                self.traffic_load,
                self.drop_call_risk,
            ],
            dtype=np.float32,
        )


@dataclass(frozen=True)
class RadioResult:
    """Detailed radio output for logging and downstream simulation steps."""

    metrics: NetworkMetrics
    tx_power_dbm: np.ndarray
    rsrp_dbm: np.ndarray
    received_power_mw: np.ndarray
    sinr_linear: np.ndarray
    serving_cell: np.ndarray
    ue_count_per_cell: np.ndarray
    capacity_bps_per_ue: np.ndarray
    prb_usage_per_cell: np.ndarray
    drop_rate: float


class RadioModel:
    """Simplified vectorized radio model from the simulator docs."""

    def __init__(
        self,
        scenario_config: Any,
        network_config: Any,
        qos_config: Any | None = None,
        seed: int | None = None,
    ) -> None:
        self.scenario_config = scenario_config
        self.network_config = network_config
        self.qos_config = qos_config
        self.seed = seed if seed is not None else self._get_scenario("seed", 42)
        self.rng = np.random.default_rng(self.seed)

        self.frequency_ghz = float(self._get_scenario("carrier_frequency_ghz", 4.0))
        self.bandwidth_hz = float(self._get_scenario("system_bandwidth_hz", 200e6))
        self.efficiency = float(self._get_network("spectral_efficiency_factor", 0.6))
        self.min_tx_power_dbm = float(self._get_scenario("min_tx_power_dbm", 10.0))
        self.max_tx_power_dbm = float(self._get_scenario("max_tx_power_dbm", 23.0))
        self.shadow_std_db = float(self._get_network("shadow_fading_std_db", 3.0))
        self.base_latency_ms = float(self._get_network("base_latency_ms", 5.0))
        self.severe_sinr_outage_threshold = float(
            self._get_network("severe_sinr_outage_threshold_linear", 0.05)
        )
        self.minimum_power_capacity_factor = float(
            self._get_network("minimum_power_capacity_factor", 0.10)
        )
        if not 0.0 <= self.minimum_power_capacity_factor <= 1.0:
            raise ValueError("minimum_power_capacity_factor must be in [0, 1]")
        self.prb_threshold = float(self._get_qos("prb_usage_threshold", 0.90))
        self.rsrp_serving_threshold_dbm = float(
            self._get_qos("rsrp_serving_threshold_dbm", -110.0)
        )

        self.noise_mw = self._thermal_noise_mw()

    def evaluate(
        self,
        layout: BaseStationLayout,
        user_state: UserState,
        power_level: float | np.ndarray,
        traffic_load: float,
        traffic_demand_bps: float,
    ) -> RadioResult:
        """Evaluate radio metrics for active UEs at one timestep."""

        active_positions = user_state.active_positions_m
        num_cells = layout.num_cells
        active_ues = len(active_positions)

        power_levels = self._power_levels(power_level, num_cells)
        tx_power_dbm = self.min_tx_power_dbm + power_levels * (
            self.max_tx_power_dbm - self.min_tx_power_dbm
        )

        if active_ues == 0:
            return self._empty_result(num_cells, tx_power_dbm, float(traffic_load))

        rsrp_dbm, received_power_mw = self._received_power(
            layout.positions_m, active_positions, tx_power_dbm, power_levels
        )
        serving_cell = np.argmax(received_power_mw, axis=0).astype(np.int32)
        ue_count_per_cell = np.bincount(serving_cell, minlength=num_cells).astype(np.int32)
        sinr_linear = self._sinr(received_power_mw, serving_cell)
        capacity_bps_per_ue = self._capacity_bps(
            sinr_linear,
            serving_cell,
            ue_count_per_cell,
            power_levels,
        )
        prb_usage_per_cell = self._prb_usage(
            serving_cell=serving_cell,
            ue_count_per_cell=ue_count_per_cell,
            capacity_bps_per_ue=capacity_bps_per_ue,
            traffic_demand_bps=traffic_demand_bps,
        )
        latency_ms = self._latency_ms(prb_usage_per_cell)
        serving_rsrp_dbm = rsrp_dbm[serving_cell, np.arange(active_ues)]
        drop_rate = self._drop_rate(
            serving_rsrp_dbm=serving_rsrp_dbm,
            sinr_linear=sinr_linear,
            serving_cell=serving_cell,
            prb_usage_per_cell=prb_usage_per_cell,
        )

        metrics = NetworkMetrics(
            prb_usage=float(np.mean(prb_usage_per_cell)),
            cpu_usage=float(np.clip(np.mean(prb_usage_per_cell) * 0.85 + traffic_load * 0.15, 0.0, 1.0)),
            rsrp_dbm=float(np.mean(serving_rsrp_dbm)),
            sinr_linear=float(np.mean(sinr_linear)),
            latency_ms=float(latency_ms),
            traffic_load=float(traffic_load),
            drop_call_risk=drop_rate,
        )

        return RadioResult(
            metrics=metrics,
            tx_power_dbm=tx_power_dbm.astype(np.float32),
            rsrp_dbm=rsrp_dbm.astype(np.float32),
            received_power_mw=received_power_mw.astype(np.float32),
            sinr_linear=sinr_linear.astype(np.float32),
            serving_cell=serving_cell,
            ue_count_per_cell=ue_count_per_cell,
            capacity_bps_per_ue=capacity_bps_per_ue.astype(np.float32),
            prb_usage_per_cell=prb_usage_per_cell.astype(np.float32),
            drop_rate=drop_rate,
        )

    def _received_power(
        self,
        bs_positions_m: np.ndarray,
        ue_positions_m: np.ndarray,
        tx_power_dbm: np.ndarray,
        power_levels: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        distances_m = np.linalg.norm(
            bs_positions_m[:, None, :] - ue_positions_m[None, :, :],
            axis=2,
        )
        distances_m = np.maximum(distances_m, 1.0)

        pathloss_db = (
            32.4
            + 17.3 * np.log10(distances_m)
            + 20.0 * np.log10(self.frequency_ghz)
            + self.rng.normal(0.0, self.shadow_std_db, distances_m.shape)
        )
        rsrp_dbm = tx_power_dbm[:, None] - pathloss_db
        rsrp_dbm = np.where(power_levels[:, None] <= 0.0, -140.0, rsrp_dbm)

        fast_fading_gain = self.rng.exponential(1.0, distances_m.shape)
        received_power_mw = np.power(10.0, rsrp_dbm / 10.0) * fast_fading_gain
        received_power_mw = np.nan_to_num(received_power_mw, nan=0.0, posinf=0.0, neginf=0.0)
        return rsrp_dbm, received_power_mw

    def _sinr(self, received_power_mw: np.ndarray, serving_cell: np.ndarray) -> np.ndarray:
        ue_indices = np.arange(received_power_mw.shape[1])
        serving_power = received_power_mw[serving_cell, ue_indices]
        interference = np.sum(received_power_mw, axis=0) - serving_power
        sinr = serving_power / (interference + self.noise_mw)
        return np.where(serving_power <= 1e-15, 0.0, sinr)

    def _capacity_bps(
        self,
        sinr_linear: np.ndarray,
        serving_cell: np.ndarray,
        ue_count_per_cell: np.ndarray,
        power_levels: np.ndarray,
    ) -> np.ndarray:
        users_in_serving_cell = np.maximum(ue_count_per_cell[serving_cell], 1)
        bandwidth_per_ue = self.bandwidth_hz / users_in_serving_cell
        # The V0 action scales every cell together, so an interference-limited
        # SINR alone barely changes with power. This explicit service-capacity
        # factor preserves a meaningful power/QoS trade-off for the controlled
        # RL abstraction without claiming scheduler-level RAN realism.
        serving_power_levels = power_levels[serving_cell]
        capacity_factor = self.minimum_power_capacity_factor + (
            1.0 - self.minimum_power_capacity_factor
        ) * serving_power_levels
        capacity = (
            self.efficiency
            * bandwidth_per_ue
            * np.log2(1.0 + np.maximum(sinr_linear, 0.0))
            * capacity_factor
        )
        return np.nan_to_num(capacity, nan=0.0, posinf=0.0, neginf=0.0)

    def _prb_usage(
        self,
        serving_cell: np.ndarray,
        ue_count_per_cell: np.ndarray,
        capacity_bps_per_ue: np.ndarray,
        traffic_demand_bps: float,
    ) -> np.ndarray:
        active_ues = max(len(serving_cell), 1)
        demand_per_ue_bps = traffic_demand_bps / active_ues
        prb_usage = np.zeros(len(ue_count_per_cell), dtype=np.float32)

        for cell_index in range(len(ue_count_per_cell)):
            cell_mask = serving_cell == cell_index
            total_capacity = float(np.sum(capacity_bps_per_ue[cell_mask]))
            total_demand = float(np.sum(cell_mask) * demand_per_ue_bps)
            if total_capacity <= 0.0:
                prb_usage[cell_index] = 0.999 if total_demand > 0.0 else 0.0
            else:
                prb_usage[cell_index] = min(0.999, total_demand / total_capacity)
        return prb_usage

    def _latency_ms(self, prb_usage_per_cell: np.ndarray) -> float:
        system_prb = float(np.mean(prb_usage_per_cell))
        return self.base_latency_ms / max(1.0 - system_prb, 1e-3)

    def _drop_rate(
        self,
        *,
        serving_rsrp_dbm: np.ndarray,
        sinr_linear: np.ndarray,
        serving_cell: np.ndarray,
        prb_usage_per_cell: np.ndarray,
    ) -> float:
        serving_prb = prb_usage_per_cell[serving_cell]
        outage = (
            (serving_rsrp_dbm < self.rsrp_serving_threshold_dbm)
            | (sinr_linear < self.severe_sinr_outage_threshold)
            | (serving_prb > self.prb_threshold)
        )
        return float(np.mean(outage)) if len(outage) else 0.0

    def _empty_result(
        self,
        num_cells: int,
        tx_power_dbm: np.ndarray,
        traffic_load: float,
    ) -> RadioResult:
        metrics = NetworkMetrics(
            prb_usage=0.0,
            cpu_usage=0.0,
            rsrp_dbm=-140.0,
            sinr_linear=0.0,
            latency_ms=self.base_latency_ms,
            traffic_load=traffic_load,
            drop_call_risk=0.0,
        )
        return RadioResult(
            metrics=metrics,
            tx_power_dbm=tx_power_dbm.astype(np.float32),
            rsrp_dbm=np.empty((num_cells, 0), dtype=np.float32),
            received_power_mw=np.empty((num_cells, 0), dtype=np.float32),
            sinr_linear=np.empty(0, dtype=np.float32),
            serving_cell=np.empty(0, dtype=np.int32),
            ue_count_per_cell=np.zeros(num_cells, dtype=np.int32),
            capacity_bps_per_ue=np.empty(0, dtype=np.float32),
            prb_usage_per_cell=np.zeros(num_cells, dtype=np.float32),
            drop_rate=0.0,
        )

    def _thermal_noise_mw(self) -> float:
        boltzmann = 1.38064852e-23
        temperature_k = float(self._get_network("temperature_k", 290.0))
        noise_figure_db = float(self._get_network("noise_figure_db", 9.0))
        noise_dbm = (
            10.0 * np.log10(boltzmann * temperature_k * 1000.0)
            + 10.0 * np.log10(self.bandwidth_hz)
            + noise_figure_db
        )
        return float(np.power(10.0, noise_dbm / 10.0))

    @staticmethod
    def _power_levels(power_level: float | np.ndarray, num_cells: int) -> np.ndarray:
        if np.isscalar(power_level):
            return np.full(num_cells, np.clip(float(power_level), 0.0, 1.0), dtype=np.float32)
        levels = np.asarray(power_level, dtype=np.float32)
        if levels.shape != (num_cells,):
            raise ValueError(f"power_level array must have shape ({num_cells},)")
        return np.clip(levels, 0.0, 1.0)

    def _get_scenario(self, name: str, default: Any) -> Any:
        if isinstance(self.scenario_config, dict):
            return self.scenario_config.get(name, default)
        return getattr(self.scenario_config, name, default)

    def _get_network(self, name: str, default: Any) -> Any:
        if isinstance(self.network_config, dict):
            return self.network_config.get(name, default)
        return getattr(self.network_config, name, default)

    def _get_qos(self, name: str, default: Any) -> Any:
        scenario_value = self._get_scenario(name, None)
        if scenario_value is not None:
            return scenario_value
        if self.qos_config is None:
            return default
        if isinstance(self.qos_config, dict):
            return self.qos_config.get(name, default)
        return getattr(self.qos_config, name, default)
