"""V0 simulator control loop before Gymnasium integration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from simulation_ai.actions import CoreControl
from simulation_ai.config import OperationMode, SimulationConfig, V0_CONFIG
from simulation_ai.energy import EnergyMetrics, EnergyModel
from simulation_ai.mobility import MobilityModel, UserState
from simulation_ai.network import NetworkMetrics, RadioModel, RadioResult
from simulation_ai.reward import RewardBreakdown, V0RewardFunction
from simulation_ai.scenarios import load_scenario
from simulation_ai.traffic import TrafficGenerator, TrafficSeries, TrafficSnapshot


@dataclass(frozen=True)
class V0SimulatorState:
    """State snapshot exposed by the simulator loop."""

    step: int
    observation: np.ndarray
    traffic: TrafficSnapshot
    control: CoreControl
    network_metrics: NetworkMetrics
    energy_metrics: EnergyMetrics
    reward_breakdown: RewardBreakdown | None


@dataclass(frozen=True)
class V0StepResult:
    """Transition result returned by one simulator step."""

    observation: np.ndarray
    reward: float
    done: bool
    info: dict[str, Any]


@dataclass(frozen=True)
class V0EpisodeSummary:
    """Aggregate metrics from a complete policy rollout."""

    steps: int
    total_reward: float
    avg_reward: float
    avg_energy_w: float
    avg_energy_saving_w: float
    avg_drop_rate: float
    max_latency_ms: float


class V0Simulator:
    """Execute the V0 reactive simulator one timestep at a time."""

    def __init__(
        self,
        scenario: str | Path | dict[str, Any] = "indoor_hotspot",
        config: SimulationConfig = V0_CONFIG,
        seed: int = 42,
        initial_control: CoreControl | None = None,
    ) -> None:
        self.config = config
        self.seed = seed
        self.scenario = load_scenario(scenario) if not isinstance(scenario, dict) else scenario

        if initial_control is None:
            initial_control = CoreControl(
                power_ratio=1.0,
                energy_profile=OperationMode.PERFORMANCE,
            )
        if not isinstance(initial_control, CoreControl):
            raise TypeError("initial_control must be a CoreControl")
        self.initial_control = initial_control

        self.traffic_series: TrafficSeries | None = None
        self.mobility: MobilityModel | None = None
        self.radio: RadioModel | None = None
        self.energy: EnergyModel | None = None
        self.reward_fn: V0RewardFunction | None = None
        self.current_state: V0SimulatorState | None = None
        self.current_user_state: UserState | None = None
        self.previous_control: CoreControl | None = None
        self.pending_control: CoreControl | None = None
        self.current_step = 0

    @property
    def episode_steps(self) -> int:
        if self.traffic_series is not None:
            return self.traffic_series.episode_steps
        return int(self._get_scenario("episode_steps", 0))

    @property
    def observation_dim(self) -> int:
        return self.config.observation_dim

    def reset(self, seed: int | None = None) -> np.ndarray:
        """Reset all simulator components and return the initial observation."""

        if seed is not None:
            self.seed = seed

        self.traffic_series = TrafficGenerator(
            self.scenario,
            seed=self.seed,
        ).generate_episode(seed=self.seed)
        self.mobility = MobilityModel(self.scenario, seed=self.seed)
        self.radio = RadioModel(self.scenario, self.config.network, seed=self.seed)
        self.energy = EnergyModel(
            self.scenario,
            self.config.energy,
            self.config.reward,
        )
        self.reward_fn = V0RewardFunction(self.config.reward, self.scenario)
        self.current_step = 0
        self.previous_control = self.initial_control
        self.pending_control = self.initial_control

        first_traffic = self.traffic_series.get_step(0)
        user_state = self.mobility.reset(active_count=first_traffic.ue_count, seed=self.seed)
        self.current_user_state = user_state
        self.current_state = self._evaluate_current_state(
            step=0,
            traffic=first_traffic,
            user_state=user_state,
            control=self.initial_control,
            reward_breakdown=None,
        )
        return self.current_state.observation.copy()

    def step(self, requested_control: CoreControl) -> V0StepResult:
        """Execute one transition from a domain-level control command."""

        self._require_reset()
        assert self.traffic_series is not None
        assert self.mobility is not None
        assert self.radio is not None
        assert self.energy is not None
        assert self.reward_fn is not None
        assert self.current_state is not None
        assert self.current_user_state is not None

        if not isinstance(requested_control, CoreControl):
            raise TypeError(
                "V0Simulator.step() requires CoreControl; decode discrete actions "
                "in the Gymnasium adapter or experiment layer before calling it."
            )

        if self.current_step >= self.traffic_series.episode_steps:
            raise RuntimeError("Episode is done. Call reset() before stepping again.")

        assert self.pending_control is not None
        # Reference timing: the request at t is queued; the action already
        # pending from t-1 governs KPI, energy and reward at t.
        applied_control = self.pending_control
        traffic = self.current_state.traffic
        radio_result = self.radio.evaluate(
            layout=self.mobility.layout,
            user_state=self.current_user_state,
            power_level=applied_control.power_ratio,
            traffic_load=traffic.traffic_load,
            traffic_demand_bps=traffic.traffic_demand_bps,
        )
        energy_metrics = self.energy.evaluate(
            control=applied_control,
            traffic_load=traffic.traffic_load,
            step=self.current_step,
            previous_control=self.previous_control,
        )
        reward_breakdown = self.reward_fn.evaluate(
            radio_result.metrics,
            energy_metrics,
        )
        transition_observation = self._build_observation(
            radio_result.metrics,
            energy_metrics,
            applied_control,
        )

        transition_step = self.current_step
        self.previous_control = applied_control
        self.pending_control = requested_control
        self.current_step += 1
        done = self.current_step >= self.traffic_series.episode_steps

        if done:
            observation = transition_observation
            self.current_state = V0SimulatorState(
                step=transition_step,
                observation=observation,
                traffic=traffic,
                control=applied_control,
                network_metrics=radio_result.metrics,
                energy_metrics=energy_metrics,
                reward_breakdown=reward_breakdown,
            )
        else:
            next_traffic = self.traffic_series.get_step(self.current_step)
            self.current_user_state = self.mobility.step(
                active_count=next_traffic.ue_count,
                mobility_event=next_traffic.mobility_event,
            )
            self.current_state = self._evaluate_current_state(
                step=self.current_step,
                traffic=next_traffic,
                user_state=self.current_user_state,
                control=requested_control,
                reward_breakdown=reward_breakdown,
            )
            observation = self.current_state.observation

        return V0StepResult(
            observation=observation.copy(),
            reward=reward_breakdown.reward,
            done=done,
            info=self._build_info(
                traffic=traffic,
                requested_control=requested_control,
                applied_control=applied_control,
                radio_result=radio_result,
                energy_metrics=energy_metrics,
                reward_breakdown=reward_breakdown,
            ),
        )

    def _evaluate_current_state(
        self,
        *,
        step: int,
        traffic: TrafficSnapshot,
        user_state: UserState,
        control: CoreControl,
        reward_breakdown: RewardBreakdown | None,
    ) -> V0SimulatorState:
        assert self.mobility is not None
        assert self.radio is not None
        assert self.energy is not None

        radio_result = self.radio.evaluate(
            layout=self.mobility.layout,
            user_state=user_state,
            power_level=control.power_ratio,
            traffic_load=traffic.traffic_load,
            traffic_demand_bps=traffic.traffic_demand_bps,
        )
        energy_metrics = self.energy.evaluate(
            control=control,
            traffic_load=traffic.traffic_load,
            step=step,
            previous_control=None,
        )
        observation = self._build_observation(
            radio_result.metrics,
            energy_metrics,
            control,
        )
        return V0SimulatorState(
            step=step,
            observation=observation,
            traffic=traffic,
            control=control,
            network_metrics=radio_result.metrics,
            energy_metrics=energy_metrics,
            reward_breakdown=reward_breakdown,
        )

    def _build_observation(
        self,
        network_metrics: NetworkMetrics,
        energy_metrics: EnergyMetrics,
        previous_control: CoreControl,
    ) -> np.ndarray:
        network_state = network_metrics.as_state_vector()
        energy_state = energy_metrics.as_energy_state()
        previous_action_state = np.array(
            previous_control.as_previous_action_state(),
            dtype=np.float32,
        )
        observation = np.concatenate(
            [network_state, energy_state, previous_action_state],
        ).astype(np.float32)
        if observation.shape != (self.observation_dim,):
            raise ValueError(
                f"observation must have shape ({self.observation_dim},), got {observation.shape}"
            )
        if not np.all(np.isfinite(observation)):
            raise ValueError("observation contains non-finite values")
        return observation

    @staticmethod
    def _build_info(
        *,
        traffic: TrafficSnapshot,
        requested_control: CoreControl,
        applied_control: CoreControl,
        radio_result: RadioResult,
        energy_metrics: EnergyMetrics,
        reward_breakdown: RewardBreakdown,
    ) -> dict[str, Any]:
        return {
            "step": traffic.step,
            "traffic": {
                "traffic_load": traffic.traffic_load,
                "ue_count": traffic.ue_count,
                "traffic_demand_bps": traffic.traffic_demand_bps,
                "mobility_event": traffic.mobility_event,
            },
            "requested_control": V0Simulator._control_info(requested_control),
            "applied_control": V0Simulator._control_info(applied_control),
            "network_metrics": {
                "prb_usage": radio_result.metrics.prb_usage,
                "cpu_usage": radio_result.metrics.cpu_usage,
                "rsrp_dbm": radio_result.metrics.rsrp_dbm,
                "sinr_linear": radio_result.metrics.sinr_linear,
                "latency_ms": radio_result.metrics.latency_ms,
                "traffic_load": radio_result.metrics.traffic_load,
                "drop_call_risk": radio_result.metrics.drop_call_risk,
            },
            "energy_metrics": {
                "baseline_power_w": energy_metrics.baseline_power_w,
                "consumption_power_w": energy_metrics.consumption_power_w,
                "energy_saving_w": energy_metrics.energy_saving_w,
                "normalized_energy_saving": energy_metrics.normalized_energy_saving,
                "solar_power_available_w": energy_metrics.solar_power_available_w,
                "grid_power_w": energy_metrics.grid_power_w,
                "switching_penalty": energy_metrics.switching_penalty,
            },
            "reward": {
                "reward": reward_breakdown.reward,
                "energy_saving_term": reward_breakdown.energy_saving_term,
                "qos_violation_penalty": reward_breakdown.qos_violation_penalty,
                "switching_penalty": reward_breakdown.switching_penalty,
                "latency_violation": reward_breakdown.latency_violation,
                "drop_call_violation": reward_breakdown.drop_call_violation,
                "prb_usage_violation": reward_breakdown.prb_usage_violation,
                "cpu_usage_violation": reward_breakdown.cpu_usage_violation,
            },
        }

    @staticmethod
    def _control_info(control: CoreControl) -> dict[str, Any]:
        return {
            "power_ratio": control.power_ratio,
            "energy_profile": control.energy_profile.name,
            "energy_profile_index": int(control.energy_profile),
        }

    def _require_reset(self) -> None:
        if self.current_state is None:
            raise RuntimeError("Call reset() before step().")

    def _get_scenario(self, name: str, default: Any) -> Any:
        if isinstance(self.scenario, dict):
            return self.scenario.get(name, default)
        return getattr(self.scenario, name, default)
