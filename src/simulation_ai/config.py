"""Central configuration for the V0 reactive baseline simulator.

The values in this module follow the V0 scope described in the docs:
reactive state only, no forecast state, discrete joint actions, and a
minimal energy-saving reward with QoS and switching penalties.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Final


class OperationMode(IntEnum):
    """Discrete BTS operating modes used in the joint action space."""

    PERFORMANCE = 0
    BALANCED = 1
    GREEN = 2


OPERATION_MODES: Final[tuple[OperationMode, ...]] = (
    OperationMode.PERFORMANCE,
    OperationMode.BALANCED,
    OperationMode.GREEN,
)

POWER_LEVELS: Final[tuple[float, ...]] = tuple(round(i / 10, 1) for i in range(11))
ACTION_SPACE_SIZE: Final[int] = len(POWER_LEVELS) * len(OPERATION_MODES)


@dataclass(frozen=True)
class ScenarioConfig:
    """Static scenario parameters for the first supported V0 scenario."""

    name: str = "Indoor Hotspot"
    scenario_id: str = "indoor_hotspot"
    description: str = "3GPP Indoor hotspot deployment scenario"

    num_sites: int = 12
    num_sectors: int = 1
    num_ues: int = 120
    length_m: float = 120.0
    width_m: float = 50.0
    cell_radius_m: float = 15.0
    antenna_height_m: float = 3.0
    ue_speed_mps: float = 0.83

    sim_time_s: int = 300
    time_step_s: float = 1.0
    seed: int = 42

    @property
    def num_cells(self) -> int:
        return self.num_sites * self.num_sectors

    @property
    def episode_steps(self) -> int:
        return int(self.sim_time_s / self.time_step_s)


@dataclass(frozen=True)
class NetworkConfig:
    """Radio and traffic parameters used by the simplified 5G simulator."""

    carrier_frequency_ghz: float = 4.0
    system_bandwidth_hz: float = 200e6
    spectral_efficiency_factor: float = 0.6
    noise_figure_db: float = 9.0
    temperature_k: float = 290.0

    min_tx_power_dbm: float = 10.0
    max_tx_power_dbm: float = 23.0
    shadow_fading_std_db: float = 3.0
    sinr_drop_threshold_linear: float = 0.5

    traffic_demand_per_ue_bps: float = 5e6
    traffic_lambda: float = 20.0
    peak_hour_multiplier: float = 1.5
    base_latency_ms: float = 5.0


@dataclass(frozen=True)
class EnergyConfig:
    """Energy model and V0 energy context."""

    idle_power_w: float = 15.0
    max_power_w: float = 50.0
    solar_power_max_w: float = 600.0

    # V0 keeps these out of state/reward, but logs can still use them later.
    grid_price_per_kwh: float = 0.0
    carbon_intensity_kg_per_kwh: float = 0.0


@dataclass(frozen=True)
class QoSConfig:
    """QoS constraints for reward penalties and violation logging."""

    latency_threshold_ms: float = 50.0
    drop_call_threshold: float = 0.01
    prb_usage_threshold: float = 0.90
    cpu_usage_threshold: float = 0.90
    rsrp_serving_threshold_dbm: float = -110.0
    rsrp_target_threshold_dbm: float = -100.0
    rsrp_measurement_threshold_dbm: float = -115.0


@dataclass(frozen=True)
class RewardConfig:
    """V0 reward weights.

    r_t = alpha * EnergySaving - beta * QoSViolationPenalty
          - gamma * SwitchingPenalty
    """

    alpha_energy_saving: float = 1.0
    beta_qos_penalty: float = 2.0
    gamma_switching_penalty: float = 0.1
    latency_penalty_scale_ms: float = 100.0
    mode_switch_penalty: float = 1.0
    power_switch_penalty: float = 1.0


@dataclass(frozen=True)
class StateConfig:
    """V0 observation layout.

    BaseState_t = [NetworkState_t, EnergyState_t, PreviousAction_t]
    NetworkState_t has seven scalar metrics, EnergyState_t has two scalar
    metrics, and PreviousAction_t stores the previous power level and mode.
    """

    network_features: tuple[str, ...] = (
        "prb_usage",
        "cpu_usage",
        "rsrp",
        "sinr",
        "latency",
        "traffic_load",
        "drop_call_risk",
    )
    energy_features: tuple[str, ...] = ("solar_power", "time_of_day")
    previous_action_features: tuple[str, ...] = (
        "previous_power_level",
        "previous_operation_mode",
    )
    forecast_horizon: int = 0
    include_forecast: bool = False

    @property
    def base_dim(self) -> int:
        return (
            len(self.network_features)
            + len(self.energy_features)
            + len(self.previous_action_features)
        )

    @property
    def observation_dim(self) -> int:
        return self.base_dim + self.forecast_horizon


@dataclass(frozen=True)
class ActionConfig:
    """Discrete joint action mapping for [PowerLevel, OperationMode]."""

    power_levels: tuple[float, ...] = POWER_LEVELS
    operation_modes: tuple[OperationMode, ...] = OPERATION_MODES

    @property
    def size(self) -> int:
        return len(self.power_levels) * len(self.operation_modes)

    def encode(self, power_level: float, operation_mode: OperationMode | int) -> int:
        """Encode a joint action into a stable discrete index."""

        mode = OperationMode(operation_mode)
        power_index = self.power_levels.index(round(float(power_level), 1))
        mode_index = self.operation_modes.index(mode)
        return power_index * len(self.operation_modes) + mode_index

    def decode(self, action_index: int) -> tuple[float, OperationMode]:
        """Decode action index into (power_level, operation_mode)."""

        if not 0 <= action_index < self.size:
            raise ValueError(
                f"action_index must be in [0, {self.size - 1}], got {action_index}"
            )

        power_index, mode_index = divmod(action_index, len(self.operation_modes))
        return self.power_levels[power_index], self.operation_modes[mode_index]


@dataclass(frozen=True)
class TrainingConfig:
    """Default training parameters for the V0 baseline."""

    algorithm: str = "PPO"
    gamma: float = 0.99
    learning_rate: float = 3e-4
    rollout_steps: int = 2048
    batch_size: int = 64
    total_timesteps: int = 100_000
    log_interval: int = 10


@dataclass(frozen=True)
class SimulationConfig:
    """Complete V0 simulator configuration."""

    version: str = "V0"
    experiment_name: str = "v0_reactive_baseline"
    scenario: ScenarioConfig = field(default_factory=ScenarioConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    energy: EnergyConfig = field(default_factory=EnergyConfig)
    qos: QoSConfig = field(default_factory=QoSConfig)
    reward: RewardConfig = field(default_factory=RewardConfig)
    state: StateConfig = field(default_factory=StateConfig)
    action: ActionConfig = field(default_factory=ActionConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)

    @property
    def observation_dim(self) -> int:
        return self.state.observation_dim

    @property
    def action_space_size(self) -> int:
        return self.action.size


V0_CONFIG: Final[SimulationConfig] = SimulationConfig()
DEFAULT_CONFIG: Final[SimulationConfig] = V0_CONFIG


def decode_action(action_index: int) -> tuple[float, OperationMode]:
    """Decode a V0 action index with the default action mapping."""

    return DEFAULT_CONFIG.action.decode(action_index)


def encode_action(power_level: float, operation_mode: OperationMode | int) -> int:
    """Encode a V0 action with the default action mapping."""

    return DEFAULT_CONFIG.action.encode(power_level, operation_mode)

