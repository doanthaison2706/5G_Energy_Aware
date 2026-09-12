"""Gymnasium wrapper for the V0 reactive baseline simulator."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from simulation_ai.actions import ActionMapping, attach_action_trace
from simulation_ai.config import OperationMode, SimulationConfig, V0_CONFIG
from simulation_ai.simulator import V0Simulator


class V0GymEnv(gym.Env[np.ndarray, int]):
    """Expose :class:`V0Simulator` through the Gymnasium API."""

    metadata = {"render_modes": []}

    def __init__(
        self,
        scenario: str | Path | dict[str, Any] = "indoor_hotspot",
        config: SimulationConfig = V0_CONFIG,
        seed: int = 42,
        initial_action_index: int | None = None,
    ) -> None:
        super().__init__()
        self.action_mapping = ActionMapping.from_config(config.action)
        self.initial_action = (
            self.action_mapping.decode(initial_action_index)
            if initial_action_index is not None
            else self.action_mapping.decode(
                self.action_mapping.encode(1.0, OperationMode.PERFORMANCE)
            )
        )
        self._pending_action = self.initial_action
        self.simulator = V0Simulator(
            scenario=scenario,
            config=config,
            seed=seed,
            initial_control=self.initial_action.as_core_control(),
        )
        self.observation_space = self._build_observation_space()
        self.action_space = spaces.Discrete(config.action_space_size)

    @property
    def episode_steps(self) -> int:
        return self.simulator.episode_steps

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Reset the V0 simulator and return the initial observation and info."""

        super().reset(seed=seed)
        if seed is not None:
            self.action_space.seed(seed)
        observation = self.simulator.reset(seed=seed)
        self._pending_action = self.initial_action
        self._validate_observation(observation)

        info: dict[str, Any] = {"episode_steps": self.simulator.episode_steps}
        if self.simulator.current_state is not None:
            info["step"] = self.simulator.current_state.step
        if options:
            info["reset_options"] = dict(options)
        return observation, info

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        """Execute one discrete V0 action."""

        if not self.action_space.contains(action):
            raise ValueError(
                f"action must be in Discrete({self.action_space.n}), got {action}"
            )

        decoded_action = self.action_mapping.decode(int(action))
        result = self.simulator.step(decoded_action.as_core_control())
        attach_action_trace(
            result.info,
            requested_action=decoded_action,
            applied_action=self._pending_action,
        )
        self._pending_action = decoded_action
        self._validate_observation(result.observation)
        if not np.isfinite(result.reward):
            raise ValueError(f"reward must be finite, got {result.reward}")

        terminated = bool(result.done)
        truncated = False
        return (
            result.observation,
            float(result.reward),
            terminated,
            truncated,
            result.info,
        )

    def _validate_observation(self, observation: np.ndarray) -> None:
        if observation.shape != self.observation_space.shape:
            raise ValueError(
                f"observation must have shape {self.observation_space.shape}, "
                f"got {observation.shape}"
            )
        if observation.dtype != np.float32:
            raise ValueError(f"observation dtype must be float32, got {observation.dtype}")
        if not np.all(np.isfinite(observation)):
            raise ValueError("observation contains non-finite values")

    def _build_observation_space(self) -> spaces.Box:
        max_float = np.finfo(np.float32).max
        solar_max_w = float(self._get_scenario("solar_power_max_w", max_float))
        mode_max = float(len(self.action_mapping.operation_modes) - 1)

        low = np.array(
            [
                0.0,  # prb_usage
                0.0,  # cpu_usage
                -140.0,  # rsrp_dbm
                0.0,  # sinr_linear
                0.0,  # latency_ms
                0.0,  # traffic_load
                0.0,  # drop_call_risk
                0.0,  # solar_power_available_w
                0.0,  # time_of_day
                0.0,  # previous_power_level
                0.0,  # previous_operation_mode
            ],
            dtype=np.float32,
        )
        high = np.array(
            [
                1.0,
                1.0,
                0.0,
                max_float,
                max_float,
                1.0,
                1.0,
                solar_max_w,
                1.0,
                1.0,
                mode_max,
            ],
            dtype=np.float32,
        )
        if low.shape != (self.simulator.observation_dim,):
            raise ValueError(
                "observation bounds must match the configured V0 observation dimension"
            )
        return spaces.Box(low=low, high=high, dtype=np.float32)

    def _get_scenario(self, name: str, default: Any) -> Any:
        scenario = self.simulator.scenario
        if isinstance(scenario, dict):
            return scenario.get(name, default)
        return getattr(scenario, name, default)


def make_v0_env(
    scenario: str | Path | dict[str, Any] = "indoor_hotspot",
    config: SimulationConfig = V0_CONFIG,
    seed: int = 42,
    initial_action_index: int | None = None,
) -> V0GymEnv:
    """Factory used by training scripts and vectorized environment builders."""

    return V0GymEnv(
        scenario=scenario,
        config=config,
        seed=seed,
        initial_action_index=initial_action_index,
    )
