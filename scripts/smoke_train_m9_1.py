"""Chạy tiny PPO smoke-train để kiểm tra pipeline M9.1.

Lệnh này chỉ chạy tối đa 256 timesteps trên CPU. Nó không dùng để đánh giá
chất lượng model và không thay thế full training của M9.2.

Chạy từ thư mục gốc repo:
    python3 scripts/smoke_train_m9_1.py
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.training import (  # noqa: E402
    M91MetricsSummary,
    M91TrainingResult,
    run_m9_1_tiny_training,
    summarize_m9_1_metrics,
)


def print_result(result: M91TrainingResult, summary: M91MetricsSummary) -> None:
    """Print pipeline validation and suspicious quality metrics to terminal."""

    print("")
    print("M9.1 result summary")
    print(f"run_dir={result.run_dir}")
    print(f"trained_timesteps={result.trained_timesteps}")
    print(f"metrics_rows={summary.rows}")
    print(f"predicted_action={result.predicted_action}")
    print(f"avg_reward={summary.avg_reward:.6f}")
    print(f"reward_range=[{summary.min_reward:.6f}, {summary.max_reward:.6f}]")
    print(
        "worst_step="
        f"{summary.worst_timestep} action={summary.worst_action_index} "
        f"reward={summary.min_reward:.6f}"
    )
    print(f"avg_energy_saving_w={summary.avg_energy_saving_w:.6f}")
    print(f"max_latency_ms={summary.max_latency_ms:.6f}")
    print(f"max_drop_call_risk={summary.max_drop_call_risk:.6f}")
    print(f"negative_reward_steps={summary.negative_reward_steps}")
    print(f"qos_violation_steps={summary.qos_violation_steps}")
    print(f"unique_actions={summary.unique_actions}")
    print(f"result_status={'warning' if summary.has_warnings else 'clean'}")
    if summary.has_warnings:
        print(
            "warning=finite metrics were produced, but the tiny policy had "
            "negative reward, QoS violation, or drop-call risk"
        )
    print("m9_1_pipeline=pass")


def main() -> None:
    print("M9.1 tiny PPO pipeline smoke-train")
    print("local_guard=cpu_only max_timesteps=256")
    result = run_m9_1_tiny_training()
    summary = summarize_m9_1_metrics(result.metrics_path)
    print_result(result, summary)


if __name__ == "__main__":
    main()
