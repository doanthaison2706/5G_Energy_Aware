"""Tests for the V0 simulator control loop."""

from __future__ import annotations

import inspect

import numpy as np
import pytest

from simulation_ai.actions import ActionMapping
from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.evaluation import run_policy
from simulation_ai.simulator import V0Simulator


def test_reset_returns_valid_initial_state() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    observation = simulator.reset(seed=42)

    assert observation.shape == (V0_CONFIG.observation_dim,)
    assert observation.dtype == np.float32
    assert np.all(np.isfinite(observation))
    assert simulator.current_step == 0
    assert simulator.previous_control is not None
    assert simulator.previous_control.energy_profile == OperationMode.PERFORMANCE


def test_step_queues_action_then_applies_it_on_next_transition() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    simulator.reset(seed=42)
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)

    green_action = action_mapping.encode(0.5, OperationMode.GREEN)
    decoded_green = action_mapping.decode(green_action)
    first_result = simulator.step(decoded_green.as_core_control())

    assert first_result.observation.shape == (V0_CONFIG.observation_dim,)
    assert np.all(np.isfinite(first_result.observation))
    assert np.isfinite(first_result.reward)
    assert first_result.info["step"] == 0
    assert first_result.info["requested_control"]["energy_profile"] == "GREEN"
    assert first_result.info["applied_control"]["energy_profile"] == "PERFORMANCE"
    assert "action" not in first_result.info
    assert first_result.info["reward"]["switching_penalty"] == 0.0
    assert simulator.current_step == 1
    assert simulator.previous_control is not None
    assert simulator.previous_control.energy_profile == OperationMode.PERFORMANCE
    assert simulator.pending_control is not None
    assert simulator.pending_control.energy_profile == OperationMode.GREEN

    balanced_action = action_mapping.encode(0.8, OperationMode.BALANCED)
    second_result = simulator.step(
        action_mapping.decode(balanced_action).as_core_control()
    )

    assert second_result.info["step"] == 1
    assert second_result.info["applied_control"]["energy_profile"] == "GREEN"
    assert second_result.info["applied_control"]["power_ratio"] == pytest.approx(0.5)
    assert second_result.info["reward"]["switching_penalty"] > 0.0
    assert not second_result.done


def test_step_rejects_raw_discrete_action_index() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    simulator.reset(seed=42)

    with pytest.raises(TypeError, match="requires CoreControl"):
        simulator.step(17)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="requires CoreControl"):
        simulator.step(ActionMapping.from_config(V0_CONFIG.action).decode(17))  # type: ignore[arg-type]


def test_simulator_does_not_expose_discrete_action_mapping() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)

    assert not hasattr(simulator, "action_mapping")
    assert not hasattr(simulator, "action_space_size")
    assert "initial_action_index" not in inspect.signature(V0Simulator).parameters


def test_policy_rollout_returns_episode_summary() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)

    summary = run_policy(
        simulator,
        lambda _observation, state: (
            action_mapping.decode(action_mapping.encode(1.0, OperationMode.PERFORMANCE))
            if state.traffic.traffic_load >= 0.75
            else action_mapping.decode(action_mapping.encode(0.8, OperationMode.BALANCED))
            if state.traffic.traffic_load >= 0.50
            else action_mapping.decode(action_mapping.encode(0.5, OperationMode.GREEN))
        ),
        seed=42,
    )

    assert summary.steps == simulator.episode_steps
    assert np.isfinite(summary.total_reward)
    assert np.isfinite(summary.avg_reward)
    assert summary.avg_energy_w > 0.0
    assert summary.avg_energy_saving_w >= 0.0
    assert 0.0 <= summary.avg_drop_rate <= 1.0
    assert summary.max_latency_ms > 0.0


def test_step_after_episode_done_raises() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    simulator.reset(seed=42)
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)
    green_action = action_mapping.encode(0.5, OperationMode.GREEN)
    decoded_green_action = action_mapping.decode(green_action)

    for _ in range(simulator.episode_steps):
        result = simulator.step(decoded_green_action.as_core_control())

    assert result.done
    with pytest.raises(RuntimeError):
        simulator.step(decoded_green_action.as_core_control())
