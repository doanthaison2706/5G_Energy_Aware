"""M7 validation tests for the V0 Gymnasium environment."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from simulation_ai.actions import ActionMapping
from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.envs import V0GymEnv, make_v0_env
from simulation_ai.simulator import V0Simulator


FIXED_GREEN_ACTION = 17
SMOKE_STEPS = 20
SMOKE_AVG_ENERGY_W = 246.136
SMOKE_AVG_ENERGY_SAVING_W = 353.864
SMOKE_AVG_DROP_RATE = 0.000
SMOKE_AVG_REWARD = 0.835
SMOKE_MAX_LATENCY_MS = 5.838


def assert_valid_observation(env: V0GymEnv, observation: np.ndarray) -> None:
    assert observation.shape == env.observation_space.shape
    assert observation.dtype == np.float32
    assert np.all(np.isfinite(observation))
    assert env.observation_space.contains(observation)


def assert_valid_reward(reward: float, info: dict[str, object]) -> None:
    assert isinstance(reward, float)
    assert np.isfinite(reward)

    reward_info = info["reward"]
    assert isinstance(reward_info, dict)
    assert reward_info["reward"] == pytest.approx(reward)

    for key in (
        "energy_saving_term",
        "qos_violation_penalty",
        "switching_penalty",
        "latency_violation",
        "drop_call_violation",
        "prb_usage_violation",
        "cpu_usage_violation",
    ):
        assert np.isfinite(reward_info[key])


def fixed_action_rollout(
    env: V0GymEnv,
    action: int,
    max_steps: int | None = None,
) -> dict[str, float | int]:
    observation, _ = env.reset(seed=42)
    assert_valid_observation(env, observation)

    total_energy_w = 0.0
    total_energy_saving_w = 0.0
    total_drop_rate = 0.0
    total_reward = 0.0
    max_latency_ms = 0.0
    steps = 0
    terminated = False

    while not terminated:
        observation, reward, terminated, truncated, info = env.step(action)
        network = info["network_metrics"]
        energy = info["energy_metrics"]

        assert_valid_observation(env, observation)
        assert_valid_reward(reward, info)
        assert truncated is False

        total_energy_w += energy["consumption_power_w"]
        total_energy_saving_w += energy["energy_saving_w"]
        total_drop_rate += network["drop_call_risk"]
        total_reward += reward
        max_latency_ms = max(max_latency_ms, network["latency_ms"])
        steps += 1

        if max_steps is not None and steps >= max_steps:
            break

    return {
        "steps": steps,
        "avg_energy_w": total_energy_w / steps,
        "avg_energy_saving_w": total_energy_saving_w / steps,
        "avg_drop_rate": total_drop_rate / steps,
        "avg_reward": total_reward / steps,
        "total_reward": total_reward,
        "max_latency_ms": max_latency_ms,
        "terminated": int(terminated),
    }


def test_m7_gym_checker_passes() -> None:
    """M7: Gym checker pass."""

    check_env(V0GymEnv("indoor_hotspot", config=V0_CONFIG, seed=42), skip_render_check=True)


def test_m7_observation_valid_across_random_steps() -> None:
    """M7: observation valid."""

    env = make_v0_env(seed=42)
    observation, info = env.reset(seed=42)

    assert_valid_observation(env, observation)
    assert info["episode_steps"] == env.episode_steps

    for _ in range(50):
        observation, reward, terminated, truncated, step_info = env.step(
            int(env.action_space.sample())
        )
        assert_valid_observation(env, observation)
        assert_valid_reward(reward, step_info)
        assert truncated is False
        if terminated:
            break


def test_m7_action_valid_for_entire_discrete_space() -> None:
    """M7: action valid."""

    env = make_v0_env(seed=42)
    assert env.action_space.n == V0_CONFIG.action_space_size

    for action in range(env.action_space.n):
        env.reset(seed=42)
        observation, reward, terminated, truncated, info = env.step(action)

        assert env.action_space.contains(action)
        assert_valid_observation(env, observation)
        assert_valid_reward(reward, info)
        assert isinstance(terminated, bool)
        assert truncated is False
        assert info["action"]["action_index"] == action

    invalid_actions: Iterable[int] = (-1, env.action_space.n)
    for action in invalid_actions:
        env.reset(seed=42)
        with pytest.raises(ValueError):
            env.step(action)


def test_m7_episode_valid_for_multiple_random_rollouts() -> None:
    """M7: episode valid."""

    for seed in (1, 7, 42):
        env = make_v0_env(seed=seed)
        observation, _ = env.reset(seed=seed)
        assert_valid_observation(env, observation)

        steps = 0
        terminated = False
        truncated = False
        while not (terminated or truncated):
            observation, reward, terminated, truncated, info = env.step(
                int(env.action_space.sample())
            )
            assert_valid_observation(env, observation)
            assert_valid_reward(reward, info)
            assert truncated is False
            steps += 1

        assert terminated is True
        assert steps == env.episode_steps
        with pytest.raises(RuntimeError):
            env.step(0)


def test_m7_reward_valid_for_fixed_green_episode() -> None:
    """M7: reward valid."""

    env = make_v0_env(seed=42)
    metrics = fixed_action_rollout(env, FIXED_GREEN_ACTION)

    assert metrics["steps"] == env.episode_steps
    assert metrics["terminated"] == 1
    assert np.isfinite(metrics["total_reward"])
    assert metrics["avg_energy_w"] > 0.0
    assert metrics["avg_energy_saving_w"] >= 0.0
    assert 0.0 <= metrics["avg_drop_rate"] <= 1.0
    assert metrics["max_latency_ms"] > 0.0


def test_m7_fixed_policy_consistency_passes() -> None:
    """M7: fixed-policy consistency pass."""

    expected_power, expected_mode = V0_CONFIG.action.decode(FIXED_GREEN_ACTION)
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
    decoded_action = ActionMapping.from_config(V0_CONFIG.action).decode(FIXED_GREEN_ACTION)
    while True:
        env_observation, env_reward, terminated, truncated, env_info = env.step(
            FIXED_GREEN_ACTION
        )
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

        total_env_reward += env_reward
        total_simulator_reward += simulator_result.reward
        steps += 1
        if terminated:
            break

    assert steps == simulator.episode_steps
    assert total_env_reward == pytest.approx(total_simulator_reward)

    smoke_env = make_v0_env(seed=42)
    smoke_metrics = fixed_action_rollout(
        smoke_env,
        FIXED_GREEN_ACTION,
        max_steps=SMOKE_STEPS,
    )
    assert smoke_metrics["steps"] == SMOKE_STEPS
    assert smoke_metrics["avg_energy_w"] == pytest.approx(SMOKE_AVG_ENERGY_W, abs=0.005)
    assert smoke_metrics["avg_energy_saving_w"] == pytest.approx(
        SMOKE_AVG_ENERGY_SAVING_W,
        abs=0.005,
    )
    assert smoke_metrics["avg_drop_rate"] == pytest.approx(
        SMOKE_AVG_DROP_RATE,
        abs=0.0005,
    )
    assert smoke_metrics["avg_reward"] == pytest.approx(SMOKE_AVG_REWARD, abs=0.0005)
    assert smoke_metrics["max_latency_ms"] == pytest.approx(
        SMOKE_MAX_LATENCY_MS,
        abs=0.005,
    )


def test_m7_step_returns_next_decision_state_without_repeating_traffic_step() -> None:
    env = make_v0_env(seed=42)
    observation, info = env.reset(seed=42)
    assert info["step"] == 0

    action = FIXED_GREEN_ACTION
    observation, _, terminated, truncated, step_info = env.step(action)

    assert step_info["step"] == 0
    assert env.simulator.current_state is not None
    assert env.simulator.current_state.step == 1
    assert env.simulator.current_state.traffic.step == 1
    assert observation[5] == pytest.approx(env.simulator.current_state.traffic.traffic_load)
    assert terminated is False
    assert truncated is False
