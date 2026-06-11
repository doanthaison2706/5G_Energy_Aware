"""Non-training tests for the M9.2 full PPO pipeline."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from simulation_ai.envs import make_v0_env
from simulation_ai.training import (
    FixedEvaluationSeed,
    M92FullTrainingConfig,
    make_m9_2_evaluation_env,
    make_m9_2_training_env,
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
