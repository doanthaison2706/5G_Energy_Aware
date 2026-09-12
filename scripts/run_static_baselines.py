"""Chạy các policy baseline tĩnh M8 cho V0.

Chạy từ thư mục gốc repo:
    python3 scripts/run_static_baselines.py
"""

from __future__ import annotations

from pathlib import Path
import argparse
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
# Script được chạy trực tiếp, nên thêm src/ vào import path giống các script V0 khác.
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.baselines import (  # noqa: E402
    BalancedModePolicy,
    GreenModePolicy,
    PerformanceModePolicy,
    RuleBasedTrafficPolicy,
    StaticBaselinePolicy,
)
from simulation_ai.actions import ActionMapping  # noqa: E402
from simulation_ai.config import V0_CONFIG  # noqa: E402
from simulation_ai.evaluation import run_policy  # noqa: E402
from simulation_ai.simulator import V0EpisodeSummary, V0Simulator  # noqa: E402


BASELINE_POLICIES: tuple[type[StaticBaselinePolicy], ...] = (
    PerformanceModePolicy,
    BalancedModePolicy,
    GreenModePolicy,
    RuleBasedTrafficPolicy,
)


def run_baselines(
    scenario: str,
    seed: int,
) -> dict[str, V0EpisodeSummary]:
    """Đánh giá toàn bộ baseline tĩnh M8 trên một scenario và seed."""

    results: dict[str, V0EpisodeSummary] = {}
    for policy_cls in BASELINE_POLICIES:
        # Mỗi policy dùng simulator mới để metrics không bị ảnh hưởng bởi state cũ.
        simulator = V0Simulator(scenario, config=V0_CONFIG, seed=seed)
        policy = policy_cls(ActionMapping.from_config(V0_CONFIG.action))
        results[policy.name] = run_policy(simulator, policy, seed=seed)
    return results


def print_results(results: dict[str, V0EpisodeSummary]) -> None:
    """In metrics baseline thành bảng ổn định, dễ parse."""

    print(
        "policy steps total_reward avg_reward avg_energy_w "
        "avg_energy_saving_w avg_drop_rate max_latency_ms"
    )
    for policy_name, summary in results.items():
        print(
            f"{policy_name} "
            f"{summary.steps} "
            f"{summary.total_reward:.6f} "
            f"{summary.avg_reward:.6f} "
            f"{summary.avg_energy_w:.6f} "
            f"{summary.avg_energy_saving_w:.6f} "
            f"{summary.avg_drop_rate:.6f} "
            f"{summary.max_latency_ms:.6f}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", default="indoor_hotspot")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(f"M8 static baselines scenario={args.scenario} seed={args.seed}")
    print_results(run_baselines(scenario=args.scenario, seed=args.seed))


if __name__ == "__main__":
    main()
