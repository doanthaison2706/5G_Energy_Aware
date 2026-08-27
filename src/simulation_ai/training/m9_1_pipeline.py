"""M9.1 tiny PPO pipeline used to validate training integration."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import importlib.metadata
import json
from pathlib import Path
import subprocess
from typing import Any
from uuid import uuid4

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

from simulation_ai.config import V0_CONFIG
from simulation_ai.envs import make_v0_env
from simulation_ai.scenarios import load_scenario


@dataclass(frozen=True)
class M91TinyTrainingConfig:
    """Small local-only configuration for validating the M9.1 pipeline."""

    scenario: str | Path | dict[str, Any] = "indoor_hotspot"
    seed: int = 42
    total_timesteps: int = 128
    rollout_steps: int = 64
    batch_size: int = 32
    learning_rate: float = 3e-4
    gamma: float = 0.99
    device: str = "cpu"

    def validate(self) -> None:
        """Reject settings that are invalid or too large for an M9.1 smoke run."""

        if self.total_timesteps <= 0 or self.total_timesteps > 256:
            raise ValueError("M9.1 total_timesteps must be in [1, 256]")
        if self.rollout_steps <= 1 or self.rollout_steps > 128:
            raise ValueError("M9.1 rollout_steps must be in [2, 128]")
        if self.batch_size <= 1 or self.batch_size > self.rollout_steps:
            raise ValueError("M9.1 batch_size must be in [2, rollout_steps]")
        if self.rollout_steps % self.batch_size != 0:
            raise ValueError("M9.1 batch_size must divide rollout_steps")
        if self.device != "cpu":
            raise ValueError("M9.1 tiny training must run on cpu")
        if self.learning_rate <= 0.0:
            raise ValueError("learning_rate must be positive")
        if not 0.0 < self.gamma <= 1.0:
            raise ValueError("gamma must be in (0, 1]")


class ReproducibleEpisodeSeed(gym.Wrapper):
    """Give each training episode a different reproducible seed."""

    def __init__(self, env: gym.Env, experiment_seed: int) -> None:
        super().__init__(env)
        self.experiment_seed = int(experiment_seed)
        self.episode_index = 0
        self.episode_seeds: list[int] = []

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        if seed is not None:
            self.experiment_seed = int(seed)
            self.episode_index = 0
            self.episode_seeds.clear()

        episode_seed = self.experiment_seed + self.episode_index
        self.episode_index += 1
        self.episode_seeds.append(episode_seed)
        observation, info = self.env.reset(seed=episode_seed, options=options)
        info = dict(info)
        info["episode_seed"] = episode_seed
        return observation, info


class M91MetricsCallback(BaseCallback):
    """Write the small set of domain metrics needed to inspect an M9.1 run."""

    FIELDNAMES = (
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
    )

    def __init__(self, metrics_path: Path) -> None:
        super().__init__(verbose=0)
        self.metrics_path = metrics_path
        self._file: Any = None
        self._writer: csv.DictWriter | None = None
        self.rows_written = 0

    def _on_training_start(self) -> None:
        self._file = self.metrics_path.open("w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._file, fieldnames=self.FIELDNAMES)
        self._writer.writeheader()

    def _on_step(self) -> bool:
        assert self._writer is not None
        infos = self.locals.get("infos", [])
        rewards = np.asarray(self.locals.get("rewards", []), dtype=float).reshape(-1)

        for index, info in enumerate(infos):
            action = info["action"]
            network = info["network_metrics"]
            energy = info["energy_metrics"]
            reward = info["reward"]
            row = {
                "timestep": self.num_timesteps,
                "reward": float(rewards[index]),
                "action_index": int(action["action_index"]),
                "power_level": float(action["power_level"]),
                "operation_mode": action["operation_mode"],
                "energy_consumption_w": float(energy["consumption_power_w"]),
                "energy_saving_w": float(energy["energy_saving_w"]),
                "latency_ms": float(network["latency_ms"]),
                "drop_call_risk": float(network["drop_call_risk"]),
                "qos_violation_penalty": float(reward["qos_violation_penalty"]),
                "switching_penalty": float(reward["switching_penalty"]),
            }
            numeric_values = [value for value in row.values() if not isinstance(value, str)]
            if not np.all(np.isfinite(numeric_values)):
                raise ValueError("M9.1 metrics contain a non-finite value")
            self._writer.writerow(row)
            self.rows_written += 1
        return True

    def _on_training_end(self) -> None:
        if self._file is not None:
            self._file.close()


@dataclass(frozen=True)
class M91TrainingResult:
    """Paths and basic validation output from one M9.1 tiny run."""

    run_dir: Path
    manifest_path: Path
    metrics_path: Path
    model_path: Path
    vec_normalize_path: Path
    predicted_action: int
    trained_timesteps: int
    metrics_rows: int


@dataclass(frozen=True)
class M91MetricsSummary:
    """Aggregate metrics used to inspect a completed M9.1 tiny run."""

    rows: int
    avg_reward: float
    min_reward: float
    max_reward: float
    worst_timestep: int
    worst_action_index: int
    avg_energy_saving_w: float
    max_latency_ms: float
    max_drop_call_risk: float
    negative_reward_steps: int
    qos_violation_steps: int
    unique_actions: int

    @property
    def has_warnings(self) -> bool:
        """Return whether the tiny run contains suspicious quality metrics."""

        return (
            self.negative_reward_steps > 0
            or self.qos_violation_steps > 0
            or self.max_drop_call_risk > 0.0
        )


def make_m9_1_training_env(config: M91TinyTrainingConfig) -> VecNormalize:
    """Build the monitored and normalized environment used by tiny PPO."""

    def make_env() -> Monitor:
        env = make_v0_env(scenario=config.scenario, seed=config.seed)
        seeded_env = ReproducibleEpisodeSeed(env, experiment_seed=config.seed)
        return Monitor(seeded_env)

    vector_env = DummyVecEnv([make_env])
    return VecNormalize(vector_env, norm_obs=True, norm_reward=False)


def run_m9_1_tiny_training(
    output_root: str | Path = "artifacts/m9_1",
    config: M91TinyTrainingConfig | None = None,
) -> M91TrainingResult:
    """Run the only local training path allowed in M9.1."""

    config = config or M91TinyTrainingConfig()
    config.validate()
    run_dir = _create_run_dir(Path(output_root))
    manifest_path = run_dir / "manifest.json"
    metrics_path = run_dir / "metrics.csv"
    model_path = run_dir / "model.zip"
    vec_normalize_path = run_dir / "vec_normalize.pkl"

    env = make_m9_1_training_env(config)
    callback = M91MetricsCallback(metrics_path)
    model = PPO(
        "MlpPolicy",
        env,
        seed=config.seed,
        device=config.device,
        learning_rate=config.learning_rate,
        gamma=config.gamma,
        n_steps=config.rollout_steps,
        batch_size=config.batch_size,
        verbose=0,
    )

    try:
        model.learn(total_timesteps=config.total_timesteps, callback=callback)
        model.save(run_dir / "model")
        env.save(vec_normalize_path)
        trained_timesteps = int(model.num_timesteps)
    finally:
        env.close()

    predicted_action = _validate_saved_policy(
        config=config,
        model_path=model_path,
        vec_normalize_path=vec_normalize_path,
    )
    _write_manifest(
        manifest_path=manifest_path,
        run_id=run_dir.name,
        config=config,
        trained_timesteps=trained_timesteps,
        predicted_action=predicted_action,
        metrics_rows=callback.rows_written,
    )
    return M91TrainingResult(
        run_dir=run_dir,
        manifest_path=manifest_path,
        metrics_path=metrics_path,
        model_path=model_path,
        vec_normalize_path=vec_normalize_path,
        predicted_action=predicted_action,
        trained_timesteps=trained_timesteps,
        metrics_rows=callback.rows_written,
    )


def summarize_m9_1_metrics(metrics_path: str | Path) -> M91MetricsSummary:
    """Read an M9.1 metrics file and return a compact quality summary."""

    with Path(metrics_path).open(newline="", encoding="utf-8") as metrics_file:
        rows = list(csv.DictReader(metrics_file))
    if not rows:
        raise ValueError("M9.1 metrics file contains no rows")

    rewards = np.asarray([float(row["reward"]) for row in rows], dtype=float)
    energy_savings = np.asarray(
        [float(row["energy_saving_w"]) for row in rows],
        dtype=float,
    )
    latencies = np.asarray([float(row["latency_ms"]) for row in rows], dtype=float)
    drop_call_risks = np.asarray(
        [float(row["drop_call_risk"]) for row in rows],
        dtype=float,
    )
    qos_penalties = np.asarray(
        [float(row["qos_violation_penalty"]) for row in rows],
        dtype=float,
    )
    numeric_metrics = np.concatenate(
        (rewards, energy_savings, latencies, drop_call_risks, qos_penalties)
    )
    if not np.all(np.isfinite(numeric_metrics)):
        raise ValueError("M9.1 metrics summary contains a non-finite value")

    worst_index = int(np.argmin(rewards))
    return M91MetricsSummary(
        rows=len(rows),
        avg_reward=float(np.mean(rewards)),
        min_reward=float(rewards[worst_index]),
        max_reward=float(np.max(rewards)),
        worst_timestep=int(rows[worst_index]["timestep"]),
        worst_action_index=int(rows[worst_index]["action_index"]),
        avg_energy_saving_w=float(np.mean(energy_savings)),
        max_latency_ms=float(np.max(latencies)),
        max_drop_call_risk=float(np.max(drop_call_risks)),
        negative_reward_steps=int(np.count_nonzero(rewards < 0.0)),
        qos_violation_steps=int(np.count_nonzero(qos_penalties > 0.0)),
        unique_actions=len({int(row["action_index"]) for row in rows}),
    )


def _validate_saved_policy(
    *,
    config: M91TinyTrainingConfig,
    model_path: Path,
    vec_normalize_path: Path,
) -> int:
    base_env = DummyVecEnv(
        [
            lambda: Monitor(
                ReproducibleEpisodeSeed(
                    make_v0_env(scenario=config.scenario, seed=config.seed),
                    experiment_seed=config.seed,
                )
            )
        ]
    )
    env = VecNormalize.load(vec_normalize_path, base_env)
    env.training = False
    env.norm_reward = False
    try:
        model = PPO.load(model_path, env=env, device="cpu")
        observation = env.reset()
        action, _ = model.predict(observation, deterministic=True)
        predicted_action = int(np.asarray(action).reshape(-1)[0])
        if not env.action_space.contains(predicted_action):
            raise ValueError(f"loaded PPO predicted invalid action {predicted_action}")
        return predicted_action
    finally:
        env.close()


def _create_run_dir(output_root: Path) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / f"{timestamp}_{uuid4().hex[:8]}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def _write_manifest(
    *,
    manifest_path: Path,
    run_id: str,
    config: M91TinyTrainingConfig,
    trained_timesteps: int,
    predicted_action: int,
    metrics_rows: int,
) -> None:
    manifest = {
        "milestone": "M9.1",
        "purpose": "tiny PPO pipeline smoke validation",
        "run_id": run_id,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "training_config": asdict(config),
        "simulation_config": asdict(V0_CONFIG),
        "scenario_identity": _scenario_identity(config.scenario),
        "trained_timesteps": trained_timesteps,
        "metrics_rows": metrics_rows,
        "predicted_action": predicted_action,
        "observation_dim": V0_CONFIG.observation_dim,
        "action_space_size": V0_CONFIG.action_space_size,
        "action_mapping": [
            {
                "action_index": action_index,
                "power_level": V0_CONFIG.action.decode(action_index)[0],
                "operation_mode": V0_CONFIG.action.decode(action_index)[1].name,
            }
            for action_index in range(V0_CONFIG.action_space_size)
        ],
        "versions": {
            package: importlib.metadata.version(package)
            for package in ("stable-baselines3", "gymnasium", "numpy", "torch")
        },
        "git_commit": _get_git_commit(),
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _get_git_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


def _scenario_identity(scenario: str | Path | dict[str, Any]) -> dict[str, str]:
    """Record the immutable scenario ID alongside the experiment input."""

    normalized = scenario if isinstance(scenario, dict) else load_scenario(scenario)
    return {
        "scenario_id": str(normalized["scenario_id"]),
        "scenario_name": str(normalized["name"]),
    }
