"""Validate or explicitly launch remote-only M9.2 training phases."""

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

from simulation_ai.training import (  # noqa: E402
    M92StudyConfig,
    load_m9_2_selected_config,
    run_m9_2_study,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm-full-training",
        action="store_true",
        help="actually start the selected remote-only M9.2 phase",
    )
    parser.add_argument(
        "--phase",
        choices=("calibration", "tuning", "full", "all"),
        default="all",
        help="study phase to validate or run",
    )
    parser.add_argument(
        "--selected-config-manifest",
        type=Path,
        help="study/run manifest supplying the tuned config for --phase full",
    )
    args = parser.parse_args()
    config = M92StudyConfig()
    config.validate()
    selected_config = (
        load_m9_2_selected_config(args.selected_config_manifest)
        if args.selected_config_manifest
        else None
    )
    if args.phase == "full" and selected_config is None:
        parser.error("--phase full requires --selected-config-manifest")
    print(
        json.dumps(
            {
                "phase": args.phase,
                "study_config": asdict(config),
                "selected_training_config": (
                    asdict(selected_config) if selected_config else None
                ),
            },
            indent=2,
        )
    )
    if not args.confirm_full_training:
        print("dry_run=pass training_started=false")
        print("Use --confirm-full-training only on the remote training machine.")
        return
    result = run_m9_2_study(
        phase=args.phase,
        study_config=config,
        selected_config=selected_config,
    )
    print(f"study_dir={result.study_dir}")
    print(f"runs={len(result.runs)}")
    print(f"official_model={result.official_model_path}")


if __name__ == "__main__":
    main()
