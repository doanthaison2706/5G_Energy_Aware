"""Single entry point for reproducible remote/Colab M9.2 training."""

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
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("artifacts/m9_2"),
        help=(
            "persistent root for study artifacts; on Colab use a Google Drive "
            "path such as /content/drive/MyDrive/5g_training_artifacts"
        ),
    )
    parser.add_argument(
        "--study-id",
        default="m9_2_full_study",
        help="one simple directory name identifying this study",
    )
    parser.add_argument(
        "--tuning-timesteps",
        type=int,
        default=200_000,
        help="timesteps for each bounded tuning run",
    )
    parser.add_argument(
        "--final-timesteps",
        type=int,
        default=500_000,
        help="timesteps for each independent final-seed run",
    )
    parser.add_argument(
        "--final-training-seeds",
        type=int,
        nargs="+",
        default=(142, 242, 342, 442, 542),
        help="at least five distinct seeds; all must differ from the tuning seed",
    )
    args = parser.parse_args()
    config = M92StudyConfig(
        study_id=args.study_id,
        tuning_timesteps=args.tuning_timesteps,
        final_timesteps=args.final_timesteps,
        final_training_seeds=tuple(args.final_training_seeds),
    )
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
                "output_root": str(args.output_root),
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
        output_root=args.output_root,
        phase=args.phase,
        study_config=config,
        selected_config=selected_config,
    )
    print(f"study_dir={result.study_dir}")
    print(f"runs={len(result.runs)}")
    print(f"official_model={result.official_model_path}")
    print(f"official_vec_normalize={result.official_vec_normalize_path}")
    if args.phase in {"full", "all"}:
        print("m9_2_evidence=ready_for_review")
        print(
            "Review the study manifest and metrics before declaring M9.2 complete; "
            "then run pytest -q."
        )


if __name__ == "__main__":
    main()
