"""M9.2 full PPO training pipeline for remote training machines."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import importlib.metadata
import json
from pathlib import Path
import subprocess
from typing import Any, Sequence
from uuid import uuid4

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import (
    DummyVecEnv,
    VecNormalize,
    sync_envs_normalization,
)

from simulation_ai.config import V0_CONFIG
from simulation_ai.envs import make_v0_env
from simulation_ai.scenarios import load_scenario
from simulation_ai.training.m9_1_pipeline import ReproducibleEpisodeSeed


@dataclass(frozen=True)
class M92FullTrainingConfig:
    """Configuration for one full-training experiment run."""

    experiment_id: str = "calibration"
    scenario: str = "indoor_hotspot"
    training_seed: int = 42
    n_envs: int = 4
    evaluation_seeds: tuple[int, ...] = (10_001, 10_002, 10_003, 10_004, 10_005)
    total_timesteps: int = 100_000
    eval_interval: int = 10_000
    checkpoint_interval: int = 25_000
    rollout_steps: int = 2_048
    batch_size: int = 64
    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_range: float = 0.2
    entropy_coefficient: float = 0.0
    ppo_epochs: int = 10
    max_eval_qos_violation_steps: int = 5
    max_eval_action_share: float = 0.98
    device: str = "auto"

    @property
    def training_environment_seeds(self) -> tuple[int, ...]:
        """Derive reproducible independent streams for parallel environments."""

        return tuple(
            int(np.random.SeedSequence([self.training_seed, index]).generate_state(1)[0])
            for index in range(self.n_envs)
        )

    def validate(self) -> None:
        """Reject invalid experiment settings before creating artifacts."""

        if not self.experiment_id or Path(self.experiment_id).name != self.experiment_id:
            raise ValueError("experiment_id must be one non-empty path component")
        if self.training_seed < 0:
            raise ValueError("training_seed must be non-negative")
        if self.n_envs <= 0:
            raise ValueError("n_envs must be positive")
        if not self.evaluation_seeds:
            raise ValueError("evaluation_seeds must not be empty")
        if len(set(self.evaluation_seeds)) != len(self.evaluation_seeds):
            raise ValueError("evaluation_seeds must be unique")
        if min(self.evaluation_seeds) < 0:
            raise ValueError("evaluation_seeds must be non-negative")
        if self.training_seed in self.evaluation_seeds:
            raise ValueError("training_seed and evaluation_seeds must not overlap")
        stream_seeds = self.training_environment_seeds
        if len(set(stream_seeds)) != self.n_envs:
            raise ValueError("derived training environment seeds must be unique")
        if set(stream_seeds) & set(self.evaluation_seeds):
            raise ValueError("derived training seeds and evaluation_seeds must not overlap")
        if self.total_timesteps <= 0:
            raise ValueError("total_timesteps must be positive")
        if self.eval_interval <= 0 or self.checkpoint_interval <= 0:
            raise ValueError("evaluation and checkpoint intervals must be positive")
        if self.eval_interval > self.total_timesteps:
            raise ValueError("eval_interval must not exceed total_timesteps")
        if self.checkpoint_interval > self.total_timesteps:
            raise ValueError("checkpoint_interval must not exceed total_timesteps")
        if self.rollout_steps <= 1:
            raise ValueError("rollout_steps must be greater than one")
        rollout_size = self.rollout_steps * self.n_envs
        if self.batch_size <= 1 or self.batch_size > rollout_size:
            raise ValueError("batch_size must be in [2, rollout_steps * n_envs]")
        if rollout_size % self.batch_size != 0:
            raise ValueError("batch_size must divide rollout_steps * n_envs")
        if self.learning_rate <= 0.0:
            raise ValueError("learning_rate must be positive")
        if not 0.0 < self.gamma <= 1.0:
            raise ValueError("gamma must be in (0, 1]")
        if not 0.0 < self.gae_lambda <= 1.0:
            raise ValueError("gae_lambda must be in (0, 1]")
        if not 0.0 < self.clip_range < 1.0:
            raise ValueError("clip_range must be in (0, 1)")
        if self.entropy_coefficient < 0.0 or self.ppo_epochs <= 0:
            raise ValueError("entropy_coefficient and ppo_epochs must be valid")
        if self.max_eval_qos_violation_steps < 0:
            raise ValueError("max_eval_qos_violation_steps must be non-negative")
        if not 0.0 < self.max_eval_action_share <= 1.0:
            raise ValueError("max_eval_action_share must be in (0, 1]")


class FixedEvaluationSeed(gym.Wrapper):
    """Cycle through a fixed, reproducible set of evaluation episode seeds."""

    def __init__(self, env: gym.Env, seeds: Sequence[int]) -> None:
        if not seeds:
            raise ValueError("evaluation seeds must not be empty")
        super().__init__(env)
        self.seeds = tuple(int(seed) for seed in seeds)
        self.episode_index = 0

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        if seed is not None:
            raise ValueError("FixedEvaluationSeed controls reset seeds")
        episode_seed = self.seeds[self.episode_index % len(self.seeds)]
        self.episode_index += 1
        observation, info = self.env.reset(seed=episode_seed, options=options)
        info = dict(info)
        info["episode_seed"] = episode_seed
        return observation, info


@dataclass(frozen=True)
class M92TrainingResult:
    """Artifacts produced by one completed M9.2 training run."""

    run_dir: Path
    manifest_path: Path
    train_metrics_path: Path
    eval_metrics_path: Path
    final_model_path: Path
    final_vec_normalize_path: Path
    best_model_path: Path
    best_vec_normalize_path: Path
    trained_timesteps: int
    best_mean_reward: float | None


class M92TrainingCallback(BaseCallback):
    """Write episode metrics, checkpoint pairs, and fixed-seed evaluations."""

    TRAIN_FIELDS = (
        "timestep", "environment_index", "episode_reward", "episode_steps",
        "avg_energy_consumption_w", "avg_energy_saving_w", "avg_latency_ms",
        "max_latency_ms", "avg_drop_call_risk", "qos_violation_steps",
        "switching_steps", "action_distribution",
    )
    EVAL_FIELDS = (
        "timestep", "mean_reward", "std_reward", "min_reward", "max_reward",
        "avg_energy_consumption_w", "avg_energy_saving_w", "avg_latency_ms",
        "max_latency_ms", "avg_drop_call_risk", "qos_violation_steps",
        "switching_steps", "top_action_share", "selection_eligible",
        "action_distribution", "episode_rewards",
    )

    def __init__(
        self,
        *,
        run_dir: Path,
        eval_env: VecNormalize,
        eval_episodes: int,
        eval_interval: int,
        checkpoint_interval: int,
        max_eval_qos_violation_steps: int,
        max_eval_action_share: float,
    ) -> None:
        super().__init__(verbose=0)
        self.run_dir = run_dir
        self.eval_env = eval_env
        self.eval_episodes = eval_episodes
        self.eval_interval = eval_interval
        self.checkpoint_interval = checkpoint_interval
        self.max_eval_qos_violation_steps = max_eval_qos_violation_steps
        self.max_eval_action_share = max_eval_action_share
        self.best_mean_reward = -np.inf
        self.best_selection: dict[str, Any] | None = None
        self._next_eval = eval_interval
        self._next_checkpoint = checkpoint_interval
        self._train_file: Any = None
        self._eval_file: Any = None
        self._train_writer: csv.DictWriter | None = None
        self._eval_writer: csv.DictWriter | None = None
        self._episodes: list[dict[str, Any]] = []
        self._closed = False

    def _on_training_start(self) -> None:
        self._train_file = (self.run_dir / "train_metrics.csv").open(
            "w", newline="", encoding="utf-8"
        )
        self._eval_file = (self.run_dir / "eval_metrics.csv").open(
            "w", newline="", encoding="utf-8"
        )
        self._train_writer = csv.DictWriter(self._train_file, self.TRAIN_FIELDS)
        self._eval_writer = csv.DictWriter(self._eval_file, self.EVAL_FIELDS)
        self._train_writer.writeheader()
        self._eval_writer.writeheader()
        self._episodes = [_empty_episode() for _ in range(self.training_env.num_envs)]

    def _on_step(self) -> bool:
        assert self._train_writer is not None
        infos = self.locals.get("infos", [])
        rewards = np.asarray(self.locals.get("rewards", []), dtype=float).reshape(-1)
        dones = np.asarray(self.locals.get("dones", []), dtype=bool).reshape(-1)
        for index, (info, reward, done) in enumerate(
            zip(infos, rewards, dones, strict=True)
        ):
            _add_step(self._episodes[index], info, float(reward))
            if done:
                self._train_writer.writerow(
                    _episode_row(
                        self._episodes[index],
                        timestep=self.num_timesteps,
                        environment_index=index,
                    )
                )
                self._train_file.flush()
                self._episodes[index] = _empty_episode()

        if self.num_timesteps >= self._next_checkpoint:
            self._save_pair(f"checkpoints/step_{self.num_timesteps}")
            self._next_checkpoint += self.checkpoint_interval
        if self.num_timesteps >= self._next_eval:
            self._evaluate()
            self._next_eval += self.eval_interval
        return True

    def _on_training_end(self) -> None:
        self.close()

    def close(self) -> None:
        """Close callback-owned files and evaluation environment."""

        if self._closed:
            return
        if self._train_file is not None:
            self._train_file.close()
            self._train_file = None
        if self._eval_file is not None:
            self._eval_file.close()
            self._eval_file = None
        self.eval_env.close()
        self._closed = True

    def _save_pair(self, relative_stem: str) -> None:
        path = self.run_dir / relative_stem
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(path)
        assert isinstance(self.training_env, VecNormalize)
        self.training_env.save(path.with_name(f"{path.name}_vec_normalize.pkl"))

    def _evaluate(self) -> None:
        assert self._eval_writer is not None
        assert isinstance(self.training_env, VecNormalize)
        sync_envs_normalization(self.training_env, self.eval_env)
        self.eval_env.training = False
        self.eval_env.norm_reward = False
        episodes: list[dict[str, Any]] = []
        observation = self.eval_env.reset()
        current = _empty_episode()
        while len(episodes) < self.eval_episodes:
            action, _ = self.model.predict(observation, deterministic=True)
            observation, rewards, dones, infos = self.eval_env.step(action)
            _add_step(current, infos[0], float(rewards[0]))
            if dones[0]:
                episodes.append(current)
                current = _empty_episode()

        row = _evaluation_row(episodes, timestep=self.num_timesteps)
        action_distribution = json.loads(str(row["action_distribution"]))
        total_actions = sum(action_distribution.values())
        top_action_share = (
            max(action_distribution.values(), default=0) / total_actions
            if total_actions
            else 1.0
        )
        eligible = (
            int(row["qos_violation_steps"])
            <= self.max_eval_qos_violation_steps
            and top_action_share <= self.max_eval_action_share
        )
        row["top_action_share"] = top_action_share
        row["selection_eligible"] = eligible
        self._eval_writer.writerow(row)
        self._eval_file.flush()
        if eligible and float(row["mean_reward"]) > self.best_mean_reward:
            self.best_mean_reward = float(row["mean_reward"])
            self.best_selection = {
                "timestep": int(row["timestep"]),
                "mean_reward": float(row["mean_reward"]),
                "std_reward": float(row["std_reward"]),
                "qos_violation_steps": int(row["qos_violation_steps"]),
                "switching_steps": int(row["switching_steps"]),
                "top_action_share": top_action_share,
            }
            self._save_pair("best_model")
            source = self.run_dir / "best_model_vec_normalize.pkl"
            source.replace(self.run_dir / "best_vec_normalize.pkl")


def make_m9_2_training_env(config: M92FullTrainingConfig) -> VecNormalize:
    """Build independent monitored training environments with distinct seeds."""

    factories = [
        lambda seed=seed: Monitor(
            ReproducibleEpisodeSeed(
                make_v0_env(scenario=config.scenario, seed=seed),
                experiment_seed=seed,
            )
        )
        for seed in config.training_environment_seeds
    ]
    return VecNormalize(DummyVecEnv(factories), norm_obs=True, norm_reward=False)


def make_m9_2_evaluation_env(config: M92FullTrainingConfig) -> VecNormalize:
    """Build a non-training normalization wrapper for fixed-seed evaluation."""

    base_env = DummyVecEnv(
        [
            lambda: Monitor(
                FixedEvaluationSeed(
                    make_v0_env(scenario=config.scenario, seed=config.evaluation_seeds[0]),
                    config.evaluation_seeds,
                )
            )
        ]
    )
    return VecNormalize(base_env, training=False, norm_obs=True, norm_reward=False)


def run_m9_2_full_training(
    output_root: str | Path = "artifacts/m9_2",
    config: M92FullTrainingConfig | None = None,
) -> M92TrainingResult:
    """Run a new M9.2 experiment. This function intentionally never auto-resumes."""

    config = config or M92FullTrainingConfig()
    config.validate()
    run_dir = _create_run_dir(Path(output_root) / config.experiment_id)
    manifest_path = run_dir / "manifest.json"
    train_env = make_m9_2_training_env(config)
    eval_env = make_m9_2_evaluation_env(config)
    callback = M92TrainingCallback(
        run_dir=run_dir,
        eval_env=eval_env,
        eval_episodes=len(config.evaluation_seeds),
        eval_interval=config.eval_interval,
        checkpoint_interval=config.checkpoint_interval,
        max_eval_qos_violation_steps=config.max_eval_qos_violation_steps,
        max_eval_action_share=config.max_eval_action_share,
    )
    model = PPO(
        "MlpPolicy", train_env, seed=config.training_seed, device=config.device,
        learning_rate=config.learning_rate, gamma=config.gamma,
        gae_lambda=config.gae_lambda, clip_range=config.clip_range,
        ent_coef=config.entropy_coefficient, n_epochs=config.ppo_epochs,
        n_steps=config.rollout_steps, batch_size=config.batch_size, verbose=1,
    )
    _write_manifest(manifest_path, run_dir.name, config, status="running")
    try:
        model.learn(total_timesteps=config.total_timesteps, callback=callback)
        model.save(run_dir / "final_model")
        train_env.save(run_dir / "final_vec_normalize.pkl")
        trained_timesteps = int(model.num_timesteps)
    except BaseException:
        _write_manifest(manifest_path, run_dir.name, config, status="failed")
        raise
    finally:
        callback.close()
        train_env.close()

    best_reward = (
        None if not np.isfinite(callback.best_mean_reward) else callback.best_mean_reward
    )
    _write_manifest(
        manifest_path, run_dir.name, config, status="completed",
        trained_timesteps=trained_timesteps, best_mean_reward=best_reward,
        best_selection=callback.best_selection,
    )
    return M92TrainingResult(
        run_dir=run_dir,
        manifest_path=manifest_path,
        train_metrics_path=run_dir / "train_metrics.csv",
        eval_metrics_path=run_dir / "eval_metrics.csv",
        final_model_path=run_dir / "final_model.zip",
        final_vec_normalize_path=run_dir / "final_vec_normalize.pkl",
        best_model_path=run_dir / "best_model.zip",
        best_vec_normalize_path=run_dir / "best_vec_normalize.pkl",
        trained_timesteps=trained_timesteps,
        best_mean_reward=best_reward,
    )


def _empty_episode() -> dict[str, Any]:
    return {
        "reward": 0.0, "steps": 0, "energy": 0.0, "saving": 0.0,
        "latency": 0.0, "max_latency": 0.0, "drop_risk": 0.0,
        "qos_steps": 0, "switching_steps": 0, "actions": {},
    }


def _add_step(episode: dict[str, Any], info: dict[str, Any], reward: float) -> None:
    network = info["network_metrics"]
    energy = info["energy_metrics"]
    reward_info = info["reward"]
    action = int(info["action"]["action_index"])
    values = (
        reward, energy["consumption_power_w"], energy["energy_saving_w"],
        network["latency_ms"], network["drop_call_risk"],
        reward_info["qos_violation_penalty"], reward_info["switching_penalty"],
    )
    if not np.all(np.isfinite(values)):
        raise ValueError("M9.2 metrics contain a non-finite value")
    episode["reward"] += reward
    episode["steps"] += 1
    episode["energy"] += float(energy["consumption_power_w"])
    episode["saving"] += float(energy["energy_saving_w"])
    episode["latency"] += float(network["latency_ms"])
    episode["max_latency"] = max(episode["max_latency"], float(network["latency_ms"]))
    episode["drop_risk"] += float(network["drop_call_risk"])
    episode["qos_steps"] += int(reward_info["qos_violation_penalty"] > 0.0)
    episode["switching_steps"] += int(reward_info["switching_penalty"] > 0.0)
    episode["actions"][action] = episode["actions"].get(action, 0) + 1


def _episode_row(
    episode: dict[str, Any], *, timestep: int, environment_index: int
) -> dict[str, Any]:
    steps = max(int(episode["steps"]), 1)
    return {
        "timestep": timestep, "environment_index": environment_index,
        "episode_reward": episode["reward"], "episode_steps": episode["steps"],
        "avg_energy_consumption_w": episode["energy"] / steps,
        "avg_energy_saving_w": episode["saving"] / steps,
        "avg_latency_ms": episode["latency"] / steps,
        "max_latency_ms": episode["max_latency"],
        "avg_drop_call_risk": episode["drop_risk"] / steps,
        "qos_violation_steps": episode["qos_steps"],
        "switching_steps": episode["switching_steps"],
        "action_distribution": json.dumps(episode["actions"], sort_keys=True),
    }


def _evaluation_row(episodes: list[dict[str, Any]], *, timestep: int) -> dict[str, Any]:
    rewards = np.asarray([episode["reward"] for episode in episodes], dtype=float)
    total_steps = sum(episode["steps"] for episode in episodes)
    actions: dict[int, int] = {}
    for episode in episodes:
        for action, count in episode["actions"].items():
            actions[action] = actions.get(action, 0) + count
    return {
        "timestep": timestep, "mean_reward": float(np.mean(rewards)),
        "std_reward": float(np.std(rewards)), "min_reward": float(np.min(rewards)),
        "max_reward": float(np.max(rewards)),
        "avg_energy_consumption_w": sum(e["energy"] for e in episodes) / total_steps,
        "avg_energy_saving_w": sum(e["saving"] for e in episodes) / total_steps,
        "avg_latency_ms": sum(e["latency"] for e in episodes) / total_steps,
        "max_latency_ms": max(e["max_latency"] for e in episodes),
        "avg_drop_call_risk": sum(e["drop_risk"] for e in episodes) / total_steps,
        "qos_violation_steps": sum(e["qos_steps"] for e in episodes),
        "switching_steps": sum(e["switching_steps"] for e in episodes),
        "action_distribution": json.dumps(actions, sort_keys=True),
        "episode_rewards": json.dumps(rewards.tolist()),
    }


def _create_run_dir(output_root: Path) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / f"{timestamp}_{uuid4().hex[:8]}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def _write_manifest(
    path: Path,
    run_id: str,
    config: M92FullTrainingConfig,
    *,
    status: str,
    trained_timesteps: int = 0,
    best_mean_reward: float | None = None,
    best_selection: dict[str, Any] | None = None,
) -> None:
    manifest = {
        "milestone": "M9.2", "purpose": "full PPO training", "status": status,
        "run_id": run_id, "updated_at_utc": datetime.now(UTC).isoformat(),
        "training_config": asdict(config), "simulation_config": asdict(V0_CONFIG),
        "scenario_identity": _scenario_identity(config.scenario),
        "training_environment_seeds": config.training_environment_seeds,
        "trained_timesteps": trained_timesteps, "best_mean_reward": best_mean_reward,
        "best_selection": best_selection,
        "versions": {
            package: importlib.metadata.version(package)
            for package in ("stable-baselines3", "gymnasium", "numpy", "torch")
        },
        "git_commit": _get_git_commit(),
    }
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")


def _get_git_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


def _scenario_identity(scenario: str) -> dict[str, str]:
    normalized = load_scenario(scenario)
    return {
        "scenario_id": str(normalized["scenario_id"]),
        "scenario_name": str(normalized["name"]),
    }
