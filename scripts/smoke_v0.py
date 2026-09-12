"""Smoke test for the V0 simulator pipeline.

Run from the repository root:
    python3 scripts/smoke_v0.py
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.actions import ActionMapping, attach_action_trace
from simulation_ai.simulator import V0Simulator, V0SimulatorState


def static_v0_policy(mapping: ActionMapping, traffic_load: float) -> int:
    """Small deterministic policy to exercise action mapping in smoke runs."""

    if traffic_load >= 0.75:
        return mapping.encode(1.0, OperationMode.PERFORMANCE)
    if traffic_load >= 0.50:
        return mapping.encode(0.8, OperationMode.BALANCED)
    return mapping.encode(0.5, OperationMode.GREEN)


def main() -> None:
    seed = 42
    steps = 20

    simulator = V0Simulator("indoor_hotspot", config=V0_CONFIG, seed=seed)
    observation = simulator.reset(seed=seed)
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)
    pending_action = action_mapping.decode(
        action_mapping.encode(1.0, OperationMode.PERFORMANCE)
    )

    total_energy_w = 0.0
    total_energy_saving_w = 0.0
    total_drop_rate = 0.0
    total_reward = 0.0
    max_latency_ms = 0.0
    executed_steps = 0

    print("V0 smoke run")
    print(
        f"scenario={simulator.scenario['name']} "
        f"steps={steps} "
        f"actions={action_mapping.size} "
        f"obs_dim={len(observation)}"
    )
    print(
        "step action mode power load ue prb latency_ms drop energy_w saving_w reward qos_pen switch_pen"
    )

    for step in range(steps):
        assert isinstance(simulator.current_state, V0SimulatorState)
        traffic_load = simulator.current_state.traffic.traffic_load
        action_index = static_v0_policy(action_mapping, traffic_load)
        requested_action = action_mapping.decode(action_index)
        result = simulator.step(requested_action.as_core_control())
        attach_action_trace(
            result.info,
            requested_action=requested_action,
            applied_action=pending_action,
        )
        pending_action = requested_action
        traffic = result.info["traffic"]
        action = result.info["action"]
        network = result.info["network_metrics"]
        energy = result.info["energy_metrics"]
        reward = result.info["reward"]

        observation = result.observation
        total_energy_w += energy["consumption_power_w"]
        total_energy_saving_w += energy["energy_saving_w"]
        total_drop_rate += network["drop_call_risk"]
        total_reward += result.reward
        max_latency_ms = max(max_latency_ms, network["latency_ms"])
        executed_steps += 1

        print(
            f"{step:>4} "
            f"{action['action_index']:>6} "
            f"{action['operation_mode']:<11} "
            f"{action['power_level']:>4.1f} "
            f"{traffic['traffic_load']:>4.2f} "
            f"{traffic['ue_count']:>3} "
            f"{network['prb_usage']:>4.2f} "
            f"{network['latency_ms']:>10.2f} "
            f"{network['drop_call_risk']:>4.2f} "
            f"{energy['consumption_power_w']:>8.2f} "
            f"{energy['energy_saving_w']:>8.2f} "
            f"{result.reward:>6.2f} "
            f"{reward['qos_violation_penalty']:>7.2f} "
            f"{reward['switching_penalty']:>10.2f}"
        )
        if result.done:
            break

    avg_energy_w = total_energy_w / executed_steps
    avg_saving_w = total_energy_saving_w / executed_steps
    avg_drop_rate = total_drop_rate / executed_steps
    avg_reward = total_reward / executed_steps

    print("summary")
    print(f"avg_energy_w={avg_energy_w:.2f}")
    print(f"avg_energy_saving_w={avg_saving_w:.2f}")
    print(f"avg_drop_rate={avg_drop_rate:.3f}")
    print(f"avg_reward={avg_reward:.3f}")
    print(f"max_latency_ms={max_latency_ms:.2f}")
    print("smoke_v0=pass")


if __name__ == "__main__":
    main()
