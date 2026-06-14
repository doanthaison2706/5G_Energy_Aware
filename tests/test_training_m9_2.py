"""Non-training tests for the M9.2 full PPO pipeline."""

from __future__ import annotations

from dataclasses import replace
import json

import numpy as np
import pytest

from simulation_ai.envs import make_v0_env
from simulation_ai.training import (
    FixedEvaluationSeed,
    M92FullTrainingConfig,
    M92StudyConfig,
    default_m9_2_tuning_configs,
    load_m9_2_selected_config,
    make_m9_2_evaluation_env,
    make_m9_2_training_env,
    run_m9_2_study,
)


def test_m9_2_default_config_matches_calibration_profile() -> None:
    config = M92FullTrainingConfig()

    config.validate()

    assert config.experiment_id == "calibration"
    assert config.n_envs == 4
    assert config.training_seed == 42
    assert len(set(config.training_environment_seeds)) == config.n_envs
    assert config.total_timesteps == 100_000
    assert config.eval_interval == 10_000
    assert len(config.evaluation_seeds) == 5
    assert config.training_seed not in config.evaluation_seeds
    assert set(config.training_environment_seeds).isdisjoint(config.evaluation_seeds)


@pytest.mark.parametrize(
    "config",
    (
        replace(M92FullTrainingConfig(), training_seed=-1),
        replace(M92FullTrainingConfig(), n_envs=0),
        replace(M92FullTrainingConfig(), evaluation_seeds=(42, 10_001)),
        replace(M92FullTrainingConfig(), total_timesteps=0),
        replace(M92FullTrainingConfig(), total_timesteps=1_000, eval_interval=2_000),
        replace(
            M92FullTrainingConfig(),
            total_timesteps=1_000,
            checkpoint_interval=2_000,
        ),
        replace(M92FullTrainingConfig(), rollout_steps=10, batch_size=64),
        replace(M92FullTrainingConfig(), experiment_id="../outside"),
    ),
)
def test_m9_2_rejects_invalid_full_training_config(
    config: M92FullTrainingConfig,
) -> None:
    with pytest.raises(ValueError):
        config.validate()


def test_fixed_evaluation_seed_cycles_only_through_declared_seeds() -> None:
    env = FixedEvaluationSeed(make_v0_env(seed=1), seeds=(100, 200))

    observations = [env.reset()[0] for _ in range(3)]

    assert env.episode_index == 3
    np.testing.assert_allclose(observations[0], observations[2])
    assert not np.allclose(observations[0], observations[1])


def test_m9_2_env_factories_do_not_train_and_keep_eval_normalization_frozen() -> None:
    config = replace(
        M92FullTrainingConfig(),
        training_seed=42,
        n_envs=2,
        evaluation_seeds=(10_001, 10_002),
        rollout_steps=32,
        batch_size=32,
    )

    train_env = make_m9_2_training_env(config)
    eval_env = make_m9_2_evaluation_env(config)
    try:
        train_observation = train_env.reset()
        eval_observation = eval_env.reset()

        assert train_env.num_envs == 2
        assert train_observation.shape == (2, 11)
        assert eval_observation.shape == (1, 11)
        assert train_env.training is True
        assert eval_env.training is False
        assert train_env.norm_reward is False
        assert eval_env.norm_reward is False
    finally:
        train_env.close()
        eval_env.close()


def test_m9_2_study_requires_five_independent_final_seeds() -> None:
    with pytest.raises(ValueError):
        M92StudyConfig(final_training_seeds=(1, 2, 3, 4)).validate()
    with pytest.raises(ValueError, match="independent"):
        M92StudyConfig(final_training_seeds=(42, 142, 242, 342, 442)).validate()


def test_m9_2_full_phase_requires_selected_tuning_config() -> None:
    with pytest.raises(ValueError, match="selected tuning config"):
        run_m9_2_study(phase="full")


def test_m9_2_tuning_configs_share_evaluation_protocol() -> None:
    configs = default_m9_2_tuning_configs(M92StudyConfig())

    assert len(configs) == 4
    assert len({config.experiment_id for config in configs}) == len(configs)
    assert len({config.evaluation_seeds for config in configs}) == 1
    assert all(config.total_timesteps == 200_000 for config in configs)
    for config in configs:
        config.validate()


def test_m9_2_loads_selected_config_from_study_manifest(tmp_path) -> None:
    config = replace(M92FullTrainingConfig(), learning_rate=1e-4)
    manifest_path = tmp_path / "study_manifest.json"
    manifest_path.write_text(
        json.dumps({"selected_training_config": config.__dict__}),
        encoding="utf-8",
    )

    loaded = load_m9_2_selected_config(manifest_path)

    assert loaded == config
