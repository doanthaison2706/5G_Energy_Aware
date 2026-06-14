"""Sequential M9.2 tuning and independent multi-seed training study."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
import statistics
from typing import Any, Sequence
from uuid import uuid4

from simulation_ai.training.m9_2_pipeline import (
    M92FullTrainingConfig,
    M92TrainingResult,
    run_m9_2_full_training,
)


@dataclass(frozen=True)
class M92StudyConfig:
    """Configuration for the bounded tuning and final multi-seed phases."""

    study_id: str = "m9_2_full_study"
    tuning_seed: int = 42
    tuning_timesteps: int = 200_000
    final_timesteps: int = 500_000
    final_training_seeds: tuple[int, ...] = (142, 242, 342, 442, 542)

    def validate(self) -> None:
        if not self.study_id or Path(self.study_id).name != self.study_id:
            raise ValueError("study_id must be one non-empty path component")
        if self.tuning_timesteps <= 0 or self.final_timesteps <= 0:
            raise ValueError("study timesteps must be positive")
        if self.tuning_seed < 0:
            raise ValueError("tuning_seed must be non-negative")
        if len(self.final_training_seeds) < 5:
            raise ValueError("M9.2 final phase requires at least five training seeds")
        if len(set(self.final_training_seeds)) != len(self.final_training_seeds):
            raise ValueError("final_training_seeds must be unique")
        if self.tuning_seed in self.final_training_seeds:
            raise ValueError("final training seeds must be independent from tuning_seed")


@dataclass(frozen=True)
class M92StudyResult:
    """Artifacts produced by an M9.2 study phase."""

    study_dir: Path
    manifest_path: Path
    summary_path: Path
    selected_config: M92FullTrainingConfig
    runs: tuple[M92TrainingResult, ...]
    official_model_path: Path | None
    official_vec_normalize_path: Path | None


def default_m9_2_tuning_configs(study: M92StudyConfig) -> tuple[M92FullTrainingConfig, ...]:
    """Return a small, explicit PPO search set using shared evaluation seeds."""

    base = M92FullTrainingConfig(
        experiment_id="tuning_baseline",
        training_seed=study.tuning_seed,
        total_timesteps=study.tuning_timesteps,
        eval_interval=20_000,
        checkpoint_interval=50_000,
    )
    return (
        base,
        replace(base, experiment_id="tuning_lr_1e4", learning_rate=1e-4),
        replace(base, experiment_id="tuning_entropy_001", entropy_coefficient=0.01),
        replace(
            base,
            experiment_id="tuning_rollout_1024",
            rollout_steps=1_024,
            batch_size=64,
        ),
    )


def load_m9_2_selected_config(manifest_path: str | Path) -> M92FullTrainingConfig:
    """Load a selected study config or an individual run config."""

    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    config_data = manifest.get("selected_training_config") or manifest.get(
        "training_config"
    )
    if config_data is None:
        raise ValueError("manifest does not contain an M9.2 training config")
    config_data = dict(config_data)
    config_data["evaluation_seeds"] = tuple(config_data["evaluation_seeds"])
    config = M92FullTrainingConfig(**config_data)
    config.validate()
    return config


def run_m9_2_study(
    output_root: str | Path = "artifacts/m9_2",
    *,
    phase: str = "all",
    study_config: M92StudyConfig | None = None,
    selected_config: M92FullTrainingConfig | None = None,
) -> M92StudyResult:
    """Run calibration, bounded tuning, final seeds, or the complete study."""

    if phase not in {"calibration", "tuning", "full", "all"}:
        raise ValueError("phase must be calibration, tuning, full, or all")
    if phase == "full" and selected_config is None:
        raise ValueError("full phase requires a selected tuning config")
    study_config = study_config or M92StudyConfig()
    study_config.validate()
    if selected_config is not None:
        selected_config.validate()
    study_dir = _create_study_dir(Path(output_root) / study_config.study_id)
    runs: list[M92TrainingResult] = []
    tuning_runs: list[M92TrainingResult] = []
    final_runs: list[M92TrainingResult] = []
    chosen = selected_config

    if phase in {"calibration", "all"}:
        runs.append(
            run_m9_2_full_training(
                study_dir / "runs",
                replace(
                    M92FullTrainingConfig(),
                    experiment_id="calibration",
                    training_seed=study_config.tuning_seed,
                ),
            )
        )

    if phase in {"tuning", "all"}:
        for config in default_m9_2_tuning_configs(study_config):
            result = run_m9_2_full_training(study_dir / "runs", config)
            tuning_runs.append(result)
            runs.append(result)
        chosen = _select_run(tuning_runs)[1]

    if phase in {"full", "all"}:
        chosen = chosen or M92FullTrainingConfig()
        for seed in study_config.final_training_seeds:
            config = replace(
                chosen,
                experiment_id=f"final_seed_{seed}",
                training_seed=seed,
                total_timesteps=study_config.final_timesteps,
                eval_interval=25_000,
                checkpoint_interval=50_000,
            )
            result = run_m9_2_full_training(study_dir / "runs", config)
            final_runs.append(result)
            runs.append(result)

    chosen = chosen or M92FullTrainingConfig()
    summary_path = study_dir / "run_summary.csv"
    rows = [_result_row(result) for result in runs]
    _write_summary(summary_path, rows)

    official_model: Path | None = None
    official_vec: Path | None = None
    official_source_run: Path | None = None
    official_candidates = final_runs or tuning_runs or runs
    eligible = [
        result for result in official_candidates if result.best_mean_reward is not None
    ]
    if eligible:
        selected_result, _ = _select_run(eligible)
        official_source_run = selected_result.run_dir
        official_model = study_dir / "official_model.zip"
        official_vec = study_dir / "official_vec_normalize.pkl"
        shutil.copy2(selected_result.best_model_path, official_model)
        shutil.copy2(selected_result.best_vec_normalize_path, official_vec)

    manifest_path = study_dir / "study_manifest.json"
    manifest = {
        "milestone": "M9.2",
        "phase": phase,
        "status": "completed",
        "updated_at_utc": datetime.now(UTC).isoformat(),
        "study_config": asdict(study_config),
        "selected_training_config": asdict(chosen),
        "runs": rows,
        "final_seed_summary": _reward_summary(final_runs),
        "official_source_run": str(official_source_run) if official_source_run else None,
        "official_model": str(official_model) if official_model else None,
        "official_vec_normalize": str(official_vec) if official_vec else None,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return M92StudyResult(
        study_dir=study_dir,
        manifest_path=manifest_path,
        summary_path=summary_path,
        selected_config=chosen,
        runs=tuple(runs),
        official_model_path=official_model,
        official_vec_normalize_path=official_vec,
    )


def _result_row(result: M92TrainingResult) -> dict[str, Any]:
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    return {
        "run_dir": str(result.run_dir),
        "experiment_id": manifest["training_config"]["experiment_id"],
        "training_seed": manifest["training_config"]["training_seed"],
        "trained_timesteps": result.trained_timesteps,
        "best_mean_reward": result.best_mean_reward,
        "best_selection": json.dumps(manifest.get("best_selection"), sort_keys=True),
    }


def _select_run(
    results: Sequence[M92TrainingResult],
) -> tuple[M92TrainingResult, M92FullTrainingConfig]:
    candidates = [result for result in results if result.best_mean_reward is not None]
    if not candidates:
        raise ValueError("no eligible best checkpoint was produced")
    selected = max(candidates, key=lambda result: float(result.best_mean_reward))
    return selected, load_m9_2_selected_config(selected.manifest_path)


def _write_summary(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = (
        "run_dir",
        "experiment_id",
        "training_seed",
        "trained_timesteps",
        "best_mean_reward",
        "best_selection",
    )
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fields)
        writer.writeheader()
        writer.writerows(rows)


def _reward_summary(results: Sequence[M92TrainingResult]) -> dict[str, float | int] | None:
    rewards = [
        float(result.best_mean_reward)
        for result in results
        if result.best_mean_reward is not None
    ]
    if not rewards:
        return None
    return {
        "runs": len(rewards),
        "mean_best_reward": statistics.fmean(rewards),
        "std_best_reward": statistics.pstdev(rewards),
        "min_best_reward": min(rewards),
        "max_best_reward": max(rewards),
    }


def _create_study_dir(output_root: Path) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    study_dir = output_root / f"{timestamp}_{uuid4().hex[:8]}"
    study_dir.mkdir(parents=True, exist_ok=False)
    return study_dir
