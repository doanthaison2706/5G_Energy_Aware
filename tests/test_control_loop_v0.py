"""Tests for the V0 simulator control loop."""

from __future__ import annotations

import numpy as np
import pytest

from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.simulator import V0Simulator


def test_reset_returns_valid_initial_state() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    observation = simulator.reset(seed=42)

    assert observation.shape == (V0_CONFIG.observation_dim,)
    assert observation.dtype == np.float32
    assert np.all(np.isfinite(observation))
    assert simulator.current_step == 0
    assert simulator.previous_action is not None
    assert simulator.previous_action.operation_mode == OperationMode.PERFORMANCE


def test_step_queues_action_then_applies_it_on_next_transition() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    simulator.reset(seed=42)

    green_action = simulator.action_mapping.encode(0.5, OperationMode.GREEN)
    first_result = simulator.step(simulator.action_mapping.decode(green_action))

    assert first_result.observation.shape == (V0_CONFIG.observation_dim,)
    assert np.all(np.isfinite(first_result.observation))
    assert np.isfinite(first_result.reward)
    assert first_result.info["step"] == 0
    assert first_result.info["action"]["action_index"] == green_action
    assert first_result.info["applied_action"]["operation_mode"] == "PERFORMANCE"
    assert first_result.info["reward"]["switching_penalty"] == 0.0
    assert simulator.current_step == 1
    assert simulator.previous_action is not None
    assert simulator.previous_action.operation_mode == OperationMode.PERFORMANCE
    assert simulator.pending_action is not None
    assert simulator.pending_action.operation_mode == OperationMode.GREEN

    balanced_action = simulator.action_mapping.encode(0.8, OperationMode.BALANCED)
    second_result = simulator.step(simulator.action_mapping.decode(balanced_action))

    assert second_result.info["step"] == 1
    assert second_result.info["applied_action"]["action_index"] == green_action
    assert second_result.info["reward"]["switching_penalty"] > 0.0
    assert not second_result.done


def test_policy_rollout_returns_episode_summary() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)

    summary = simulator.run_policy(
        lambda _observation, state: (
            simulator.action_mapping.encode(1.0, OperationMode.PERFORMANCE)
            if state.traffic.traffic_load >= 0.75
            else simulator.action_mapping.encode(0.8, OperationMode.BALANCED)
            if state.traffic.traffic_load >= 0.50
            else simulator.action_mapping.encode(0.5, OperationMode.GREEN)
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
    green_action = simulator.action_mapping.encode(0.5, OperationMode.GREEN)
    decoded_green_action = simulator.action_mapping.decode(green_action)

    for _ in range(simulator.episode_steps):
        result = simulator.step(decoded_green_action)

    assert result.done
    with pytest.raises(RuntimeError):
        simulator.step(decoded_green_action)
