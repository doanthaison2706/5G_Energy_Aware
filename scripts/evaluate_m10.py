"""Chạy M10 readiness benchmark mà không train hoặc chạy M9.2."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.evaluation import evaluate_m10_readiness, write_m10_report  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", default="indoor_hotspot")
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=[10_001, 10_002, 10_003, 10_004, 10_005],
    )
    parser.add_argument("--output-dir", default="artifacts/m10")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = evaluate_m10_readiness(args.scenario, tuple(args.seeds))
    json_path, csv_path = write_m10_report(report, args.output_dir)
    print(f"scenario={report.scenario}")
    print(f"scenario_id={report.scenario_id}")
    print(f"simulation_config_version={report.simulation_config_version}")
    print(f"telecom_core_version={report.telecom_core_version}")
    print(f"seeds={report.seeds}")
    print(f"best_fixed_action={report.best_fixed_action}")
    print(f"best_fixed_reward={report.best_fixed_reward:.6f}")
    print(f"rule_based_reward={report.rule_based_reward:.6f}")
    print(f"reactive_value_demonstrated={report.reactive_value_demonstrated}")
    print(f"power_qos_tradeoff_detected={report.power_qos_tradeoff_detected}")
    print(f"operation_mode_dominance_detected={report.operation_mode_dominance_detected}")
    print(f"official_ppo_evaluation_complete={report.official_ppo_evaluation_complete}")
    print(f"json_report={json_path}")
    print(f"csv_report={csv_path}")


if __name__ == "__main__":
    main()
