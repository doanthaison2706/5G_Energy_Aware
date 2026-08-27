"""V0 simulator control loop before Gymnasium integration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from simulation_ai.actions import ActionMapping, CoreControl, DecodedAction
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
    action: DecodedAction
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
        initial_action_index: int | None = None,
    ) -> None:
        self.config = config
        self.seed = seed
        self.scenario = load_scenario(scenario) if not isinstance(scenario, dict) else scenario

        self.action_mapping = ActionMapping.from_config(config.action)
        if initial_action_index is None:
            initial_action_index = self.action_mapping.encode(
                1.0,
                OperationMode.PERFORMANCE,
            )
        self.initial_action = self.action_mapping.decode(initial_action_index)

        self.traffic_series: TrafficSeries | None = None
        self.mobility: MobilityModel | None = None
        self.radio: RadioModel | None = None
        self.energy: EnergyModel | None = None
        self.reward_fn: V0RewardFunction | None = None
        self.current_state: V0SimulatorState | None = None
        self.current_user_state: UserState | None = None
        self.previous_action: DecodedAction | None = None
        self.previous_control: CoreControl | None = None
        self.pending_action: DecodedAction | None = None
        self.current_step = 0

    @property
    def episode_steps(self) -> int:
        if self.traffic_series is not None:
            return self.traffic_series.episode_steps
        return int(self._get_scenario("episode_steps", 0))

    @property
    def observation_dim(self) -> int:
        return self.config.observation_dim

    @property
    def action_space_size(self) -> int:
        return self.action_mapping.size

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
        self.previous_action = self.initial_action
        self.previous_control = self.initial_action.as_core_control()
        self.pending_action = self.initial_action

        first_traffic = self.traffic_series.get_step(0)
        user_state = self.mobility.reset(active_count=first_traffic.ue_count, seed=self.seed)
        self.current_user_state = user_state
        self.current_state = self._evaluate_current_state(
            step=0,
            traffic=first_traffic,
            user_state=user_state,
            action=self.initial_action,
            reward_breakdown=None,
        )
        return self.current_state.observation.copy()

    def step(self, requested_action: int | np.integer | DecodedAction) -> V0StepResult:
        """Execute one simulation timestep from a Discrete(33) action index."""

        self._require_reset()
        assert self.traffic_series is not None
        assert self.mobility is not None
        assert self.radio is not None
        assert self.energy is not None
        assert self.reward_fn is not None
        assert self.current_state is not None
        assert self.current_user_state is not None

        # The public simulator API receives the same discrete action index as
        # Gymnasium. Decode it once at the boundary before using control fields.
        if isinstance(requested_action, (int, np.integer)):
            requested_action = self.action_mapping.decode(int(requested_action))

        if self.current_step >= self.traffic_series.episode_steps:
            raise RuntimeError("Episode is done. Call reset() before stepping again.")

        assert self.pending_action is not None
        # Reference timing: the request at t is queued; the action already
        # pending from t-1 governs KPI, energy and reward at t.
        applied_action = self.pending_action
        applied_control = applied_action.as_core_control()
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
            applied_action,
        )

        transition_step = self.current_step
        self.previous_action = applied_action
        self.previous_control = applied_control
        self.pending_action = requested_action
        self.current_step += 1
        done = self.current_step >= self.traffic_series.episode_steps

        if done:
            observation = transition_observation
            self.current_state = V0SimulatorState(
                step=transition_step,
                observation=observation,
                traffic=traffic,
                action=applied_action,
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
                action=requested_action,
                reward_breakdown=reward_breakdown,
            )
            observation = self.current_state.observation

        return V0StepResult(
            observation=observation.copy(),
            reward=reward_breakdown.reward,
            done=done,
            info=self._build_info(
                traffic=traffic,
                requested_action=requested_action,
                applied_action=applied_action,
                radio_result=radio_result,
                energy_metrics=energy_metrics,
                reward_breakdown=reward_breakdown,
            ),
        )

    def run_policy(
        self,
        policy: Callable[[np.ndarray, V0SimulatorState], int],
        max_steps: int | None = None,
        seed: int | None = None,
    ) -> V0EpisodeSummary:
        """Run a policy until episode end or max_steps and return aggregates."""

        observation = self.reset(seed=seed)
        total_reward = 0.0
        total_energy_w = 0.0
        total_energy_saving_w = 0.0
        total_drop_rate = 0.0
        max_latency_ms = 0.0
        steps = 0

        while True:
            assert self.current_state is not None
            requested_action = policy(observation.copy(), self.current_state)
            result = self.step(self.action_mapping.decode(requested_action))
            metrics = result.info["network_metrics"]
            energy = result.info["energy_metrics"]

            total_reward += result.reward
            total_energy_w += energy["consumption_power_w"]
            total_energy_saving_w += energy["energy_saving_w"]
            total_drop_rate += metrics["drop_call_risk"]
            max_latency_ms = max(max_latency_ms, metrics["latency_ms"])
            steps += 1
            observation = result.observation

            if result.done or (max_steps is not None and steps >= max_steps):
                break

        return V0EpisodeSummary(
            steps=steps,
            total_reward=total_reward,
            avg_reward=total_reward / max(steps, 1),
            avg_energy_w=total_energy_w / max(steps, 1),
            avg_energy_saving_w=total_energy_saving_w / max(steps, 1),
            avg_drop_rate=total_drop_rate / max(steps, 1),
            max_latency_ms=max_latency_ms,
        )

    def _evaluate_current_state(
        self,
        *,
        step: int,
        traffic: TrafficSnapshot,
        user_state: UserState,
        action: DecodedAction,
        reward_breakdown: RewardBreakdown | None,
    ) -> V0SimulatorState:
        assert self.mobility is not None
        assert self.radio is not None
        assert self.energy is not None

        radio_result = self.radio.evaluate(
            layout=self.mobility.layout,
            user_state=user_state,
            power_level=action.power_level,
            traffic_load=traffic.traffic_load,
            traffic_demand_bps=traffic.traffic_demand_bps,
        )
        energy_metrics = self.energy.evaluate(
            control=action.as_core_control(),
            traffic_load=traffic.traffic_load,
            step=step,
            previous_control=None,
        )
        observation = self._build_observation(
            radio_result.metrics,
            energy_metrics,
            action,
        )
        return V0SimulatorState(
            step=step,
            observation=observation,
            traffic=traffic,
            action=action,
            network_metrics=radio_result.metrics,
            energy_metrics=energy_metrics,
            reward_breakdown=reward_breakdown,
        )

    def _build_observation(
        self,
        network_metrics: NetworkMetrics,
        energy_metrics: EnergyMetrics,
        previous_action: DecodedAction,
    ) -> np.ndarray:
        network_state = network_metrics.as_state_vector()
        energy_state = energy_metrics.as_energy_state()
        previous_action_state = np.array(
            previous_action.as_previous_action_state(),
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
        requested_action: DecodedAction,
        applied_action: DecodedAction,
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
            # Retain ``action`` as the Gymnasium request for compatibility.
            # All metrics in this record were generated by ``applied_action``.
            "action": V0Simulator._action_info(requested_action),
            "requested_action": V0Simulator._action_info(requested_action),
            "applied_action": V0Simulator._action_info(applied_action),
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
    def _action_info(action: DecodedAction) -> dict[str, Any]:
        return {
            "action_index": action.action_index,
            "power_level": action.power_level,
            "operation_mode": action.operation_mode.name,
            "operation_mode_index": action.operation_mode_index,
        }

    def _require_reset(self) -> None:
        if self.current_state is None:
            raise RuntimeError("Call reset() before step().")

    def _get_scenario(self, name: str, default: Any) -> Any:
        if isinstance(self.scenario, dict):
            return self.scenario.get(name, default)
        return getattr(self.scenario, name, default)
