"""Tests for the M9.1 tiny PPO training pipeline."""

from __future__ import annotations

import csv
import json

import numpy as np
import pytest

from simulation_ai.envs import make_v0_env
from simulation_ai.scenarios import load_scenario
from simulation_ai.training import (
    M91TinyTrainingConfig,
    ReproducibleEpisodeSeed,
    make_m9_1_training_env,
    run_m9_1_tiny_training,
    summarize_m9_1_metrics,
)
from scripts.smoke_train_m9_1 import print_result


def test_m9_1_default_config_is_tiny_and_cpu_only() -> None:
    config = M91TinyTrainingConfig()

    config.validate()

    assert config.total_timesteps == 128
    assert config.rollout_steps == 64
    assert config.batch_size == 32
    assert config.device == "cpu"


@pytest.mark.parametrize(
    "config",
    (
        M91TinyTrainingConfig(total_timesteps=257),
        M91TinyTrainingConfig(rollout_steps=129),
        M91TinyTrainingConfig(rollout_steps=64, batch_size=48),
        M91TinyTrainingConfig(device="cuda"),
    ),
)
def test_m9_1_rejects_non_tiny_or_invalid_config(
    config: M91TinyTrainingConfig,
) -> None:
    with pytest.raises(ValueError):
        config.validate()


def test_m9_1_episode_seed_sequence_is_reproducible_and_non_repeating() -> None:
    first = ReproducibleEpisodeSeed(make_v0_env(seed=42), experiment_seed=42)
    second = ReproducibleEpisodeSeed(make_v0_env(seed=42), experiment_seed=42)

    first_observations = [first.reset()[0] for _ in range(3)]
    second_observations = [second.reset()[0] for _ in range(3)]

    assert first.episode_seeds == [42, 43, 44]
    assert second.episode_seeds == first.episode_seeds
    for first_observation, second_observation in zip(
        first_observations,
        second_observations,
        strict=True,
    ):
        np.testing.assert_allclose(first_observation, second_observation)
    assert not np.allclose(first_observations[0], first_observations[1])


def test_m9_1_vector_env_auto_reset_uses_new_episode_seed() -> None:
    scenario = load_scenario("indoor_hotspot")
    scenario["episode_steps"] = 3
    scenario["sim_time_s"] = 3.0
    config = M91TinyTrainingConfig(scenario=scenario)
    env = make_m9_1_training_env(config)
    try:
        env.reset()
        for _ in range(7):
            env.step(np.asarray([17]))
        monitor = env.venv.envs[0]
        seeded_env = monitor.env
        assert isinstance(seeded_env, ReproducibleEpisodeSeed)
        assert seeded_env.episode_seeds[:3] == [42, 43, 44]
    finally:
        env.close()


def test_m9_1_tiny_training_creates_loadable_artifacts(tmp_path) -> None:
    result = run_m9_1_tiny_training(output_root=tmp_path)

    assert result.run_dir.parent == tmp_path
    assert result.trained_timesteps == 128
    assert result.metrics_rows == result.trained_timesteps
    assert 0 <= result.predicted_action < 33

    for path in (
        result.manifest_path,
        result.metrics_path,
        result.model_path,
        result.vec_normalize_path,
    ):
        assert path.is_file()

    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert manifest["milestone"] == "M9.1"
    assert manifest["purpose"] == "tiny PPO pipeline smoke validation"
    assert manifest["run_id"] == result.run_dir.name
    assert manifest["training_config"]["device"] == "cpu"
    assert manifest["simulation_config"]["version"] == "V0_P0"
    assert manifest["simulation_config"]["telecom_core_version"] == "p0-delay-v1"
    assert manifest["scenario_identity"]["scenario_id"] == "indoor_hotspot"
    assert manifest["simulation_config"]["training"]["algorithm"] == "PPO"
    assert manifest["trained_timesteps"] == 128
    assert manifest["metrics_rows"] == 128
    assert manifest["predicted_action"] == result.predicted_action
    assert manifest["observation_dim"] == 11
    assert manifest["action_space_size"] == 33
    assert len(manifest["action_mapping"]) == 33

    with result.metrics_path.open(newline="", encoding="utf-8") as metrics_file:
        rows = list(csv.DictReader(metrics_file))
    assert len(rows) == 128
    assert set(rows[0]) == {
        "timestep",
        "reward",
        "action_index",
        "power_level",
        "operation_mode",
        "energy_consumption_w",
        "energy_saving_w",
        "latency_ms",
        "drop_call_risk",
        "qos_violation_penalty",
        "switching_penalty",
    }

    summary = summarize_m9_1_metrics(result.metrics_path)
    assert summary.rows == result.metrics_rows
    assert np.isfinite(summary.avg_reward)
    assert summary.min_reward <= summary.avg_reward <= summary.max_reward
    assert 1 <= summary.worst_timestep <= result.trained_timesteps
    assert 0 <= summary.worst_action_index < 33
    assert summary.unique_actions > 0


def test_m9_1_terminal_summary_reports_quality_warnings(tmp_path, capsys) -> None:
    result = run_m9_1_tiny_training(output_root=tmp_path)
    summary = summarize_m9_1_metrics(result.metrics_path)

    print_result(result, summary)

    output = capsys.readouterr().out
    assert "M9.1 result summary" in output
    assert f"metrics_rows={result.metrics_rows}" in output
    assert "avg_reward=" in output
    assert "reward_range=[" in output
    assert "worst_step=" in output
    assert "max_latency_ms=" in output
    assert "negative_reward_steps=" in output
    assert "qos_violation_steps=" in output
    assert "result_status=" in output
    assert "m9_1_pipeline=pass" in output
