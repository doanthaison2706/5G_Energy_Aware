"""Tests for the V0 Gymnasium environment."""

from __future__ import annotations

import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from simulation_ai.actions import ActionMapping
from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.envs import V0GymEnv, make_v0_env
from simulation_ai.simulator import V0Simulator


def test_spaces_match_v0_config() -> None:
    env = V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42)

    assert env.observation_space.shape == (V0_CONFIG.observation_dim,)
    assert env.observation_space.dtype == np.float32
    assert env.action_space.n == V0_CONFIG.action_space_size


def test_reset_returns_gymnasium_tuple() -> None:
    env = V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42)

    observation, info = env.reset(seed=42)

    assert observation.shape == (V0_CONFIG.observation_dim,)
    assert observation.dtype == np.float32
    assert np.all(np.isfinite(observation))
    assert env.observation_space.contains(observation)
    assert info["episode_steps"] == env.episode_steps
    assert info["step"] == 0


def test_random_actions_execute_without_invalid_outputs() -> None:
    env = V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42)
    env.reset(seed=42)

    for _ in range(10):
        action = int(env.action_space.sample())
        observation, reward, terminated, truncated, info = env.step(action)

        assert env.observation_space.contains(observation)
        assert np.isfinite(reward)
        assert isinstance(terminated, bool)
        assert truncated is False
        assert "network_metrics" in info
        assert "energy_metrics" in info
        assert "reward" in info
        if terminated:
            break


def test_random_policy_can_finish_full_episode() -> None:
    env = make_v0_env(seed=7)
    observation, _ = env.reset(seed=7)
    total_reward = 0.0
    steps = 0
    terminated = False
    truncated = False

    while not (terminated or truncated):
        assert env.observation_space.contains(observation)
        action = int(env.action_space.sample())
        observation, reward, terminated, truncated, _ = env.step(action)
        total_reward += reward
        steps += 1

    assert steps == env.episode_steps
    assert np.isfinite(total_reward)


def test_invalid_action_raises_value_error() -> None:
    env = V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42)
    env.reset(seed=42)

    with pytest.raises(ValueError):
        env.step(env.action_space.n)


def test_environment_passes_gymnasium_checker() -> None:
    check_env(V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42), skip_render_check=True)


def test_gym_wrapper_matches_simulator_for_full_green_episode() -> None:
    """Gym env should be a thin wrapper over V0Simulator for action 17."""

    action = 17
    expected_power, expected_mode = V0_CONFIG.action.decode(action)
    assert expected_power == 0.5
    assert expected_mode == OperationMode.GREEN

    env = make_v0_env(seed=42)
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)

    env_observation, env_info = env.reset(seed=42)
    simulator_observation = simulator.reset(seed=42)

    assert env_info["episode_steps"] == simulator.episode_steps
    np.testing.assert_allclose(env_observation, simulator_observation)

    total_env_reward = 0.0
    total_simulator_reward = 0.0
    steps = 0
    decoded_action = ActionMapping.from_config(V0_CONFIG.action).decode(action)

    while True:
        env_observation, env_reward, terminated, truncated, env_info = env.step(action)
        simulator_result = simulator.step(decoded_action.as_core_control())

        np.testing.assert_allclose(env_observation, simulator_result.observation)
        assert env_reward == pytest.approx(simulator_result.reward)
        assert terminated is simulator_result.done
        assert truncated is False
        assert env_info["network_metrics"] == simulator_result.info["network_metrics"]
        assert env_info["energy_metrics"] == simulator_result.info["energy_metrics"]
        assert env_info["reward"] == simulator_result.info["reward"]
        assert env_info["traffic"] == simulator_result.info["traffic"]
        assert env_info["requested_control"] == simulator_result.info["requested_control"]
        assert env_info["applied_control"] == simulator_result.info["applied_control"]
        assert env_info["action"]["action_index"] == action
        assert env_info["action"]["power_level"] == 0.5
        assert env_info["action"]["operation_mode"] == "GREEN"

        total_env_reward += env_reward
        total_simulator_reward += simulator_result.reward
        steps += 1

        if terminated:
            break

    assert steps == simulator.episode_steps
    assert total_env_reward == pytest.approx(total_simulator_reward)


def test_fixed_green_gym_rollout_has_valid_delayed_control_metrics() -> None:
    """The first control is initial Performance; action 17 applies at step two."""

    action = 17
    smoke_steps = 20
    expected_power, expected_mode = V0_CONFIG.action.decode(action)
    assert expected_power == 0.5
    assert expected_mode == OperationMode.GREEN

    env = make_v0_env(seed=42)
    env.reset(seed=42)

    total_energy_w = 0.0
    total_energy_saving_w = 0.0
    total_drop_rate = 0.0
    total_reward = 0.0
    max_latency_ms = 0.0
    executed_steps = 0

    for _ in range(smoke_steps):
        observation, reward, terminated, truncated, info = env.step(action)
        network = info["network_metrics"]
        energy = info["energy_metrics"]

        assert env.observation_space.contains(observation)
        assert truncated is False
        assert info["action"]["action_index"] == action
        assert info["action"]["operation_mode"] == "GREEN"
        assert info["action"]["power_level"] == 0.5

        total_energy_w += energy["consumption_power_w"]
        total_energy_saving_w += energy["energy_saving_w"]
        total_drop_rate += network["drop_call_risk"]
        total_reward += reward
        max_latency_ms = max(max_latency_ms, network["latency_ms"])
        executed_steps += 1

        if terminated:
            break

    assert executed_steps == smoke_steps
    assert total_energy_w > 0.0
    assert total_energy_saving_w >= 0.0
    assert 0.0 <= total_drop_rate <= float(executed_steps)
    assert np.isfinite(total_reward)
    assert max_latency_ms > 0.0
