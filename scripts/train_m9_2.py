"""Validate or explicitly launch the remote-only M9.2 calibration run."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.training import M92FullTrainingConfig, run_m9_2_full_training  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm-full-training",
        action="store_true",
        help="actually start the remote-only M9.2 calibration training run",
    )
    args = parser.parse_args()
    config = M92FullTrainingConfig()
    config.validate()
    print(json.dumps(asdict(config), indent=2))
    if not args.confirm_full_training:
        print("dry_run=pass training_started=false")
        print("Use --confirm-full-training only on the remote training machine.")
        return
    result = run_m9_2_full_training(config=config)
    print(f"run_dir={result.run_dir}")
    print(f"trained_timesteps={result.trained_timesteps}")
    print(f"best_mean_reward={result.best_mean_reward}")


if __name__ == "__main__":
    main()
