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

from simulation_ai.training import run_m9_1_tiny_training  # noqa: E402


def main() -> None:
    print("M9.1 tiny PPO pipeline smoke-train")
    print("local_guard=cpu_only max_timesteps=256")
    result = run_m9_1_tiny_training()
    print(f"run_dir={result.run_dir}")
    print(f"trained_timesteps={result.trained_timesteps}")
    print(f"metrics_rows={result.metrics_rows}")
    print(f"predicted_action={result.predicted_action}")
    print("m9_1_pipeline=pass")


if __name__ == "__main__":
    main()
