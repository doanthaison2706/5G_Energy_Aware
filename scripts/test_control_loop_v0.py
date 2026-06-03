"""Checks for the V0 simulator control loop.

Run from the repository root:
    python3 scripts/test_control_loop_v0.py
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.simulator import V0Simulator


def main() -> None:
    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    observation = simulator.reset(seed=42)

    assert observation.shape == (V0_CONFIG.observation_dim,)
    assert observation.dtype == np.float32
    assert np.all(np.isfinite(observation))
    assert simulator.current_step == 0
    assert simulator.previous_action is not None
    assert simulator.previous_action.operation_mode == OperationMode.PERFORMANCE

    green_action = simulator.action_mapping.encode(0.5, OperationMode.GREEN)
    first_result = simulator.step(green_action)
    assert first_result.observation.shape == (V0_CONFIG.observation_dim,)
    assert np.all(np.isfinite(first_result.observation))
    assert np.isfinite(first_result.reward)
    assert first_result.info["step"] == 0
    assert first_result.info["action"]["action_index"] == green_action
    assert first_result.info["reward"]["switching_penalty"] > 0.0
    assert simulator.current_step == 1
    assert simulator.previous_action is not None
    assert simulator.previous_action.operation_mode == OperationMode.GREEN

    balanced_action = simulator.action_mapping.encode(0.8, OperationMode.BALANCED)
    second_result = simulator.step(balanced_action)
    assert second_result.info["step"] == 1
    assert second_result.info["reward"]["switching_penalty"] > 0.0
    assert not second_result.done

    summary = simulator.run_policy(
        lambda _observation, state: (
            simulator.action_mapping.encode(1.0, OperationMode.PERFORMANCE)
            if state.traffic.traffic_load >= 0.75
            else simulator.action_mapping.encode(0.8, OperationMode.BALANCED)
            if state.traffic.traffic_load >= 0.50
            else simulator.action_mapping.encode(0.5, OperationMode.GREEN)
        ),
        seed=42,
    )
    assert summary.steps == simulator.episode_steps
    assert np.isfinite(summary.total_reward)
    assert np.isfinite(summary.avg_reward)
    assert summary.avg_energy_w > 0.0
    assert summary.avg_energy_saving_w >= 0.0
    assert 0.0 <= summary.avg_drop_rate <= 1.0
    assert summary.max_latency_ms > 0.0

    done_simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=42)
    done_simulator.reset(seed=42)
    for _ in range(done_simulator.episode_steps):
        result = done_simulator.step(green_action)
    assert result.done

    try:
        done_simulator.step(green_action)
    except RuntimeError:
        pass
    else:
        raise AssertionError("step after done should raise RuntimeError")

    print("control_loop_v0=pass")
    print(f"episode_steps={summary.steps}")
    print(f"avg_reward={summary.avg_reward:.3f}")
    print(f"avg_drop_rate={summary.avg_drop_rate:.3f}")


if __name__ == "__main__":
    main()
