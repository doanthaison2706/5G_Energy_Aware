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

from simulation_ai.actions import ActionMapping, DecodedAction
from simulation_ai.energy import EnergyModel
from simulation_ai.mobility import MobilityModel
from simulation_ai.network import RadioModel
from simulation_ai.reward import V0RewardFunction
from simulation_ai.scenarios import load_scenario
from simulation_ai.traffic import TrafficGenerator
from src.simulation_ai.config import OperationMode, V0_CONFIG


def static_v0_policy(mapping: ActionMapping, traffic_load: float) -> DecodedAction:
    """Small deterministic policy to exercise action mapping in smoke runs."""

    if traffic_load >= 0.75:
        return mapping.decode(mapping.encode(1.0, OperationMode.PERFORMANCE))
    if traffic_load >= 0.50:
        return mapping.decode(mapping.encode(0.8, OperationMode.BALANCED))
    return mapping.decode(mapping.encode(0.5, OperationMode.GREEN))


def main() -> None:
    scenario = load_scenario("indoor_hotspot")
    seed = 42
    steps = 20

    action_mapping = ActionMapping.from_config(V0_CONFIG.action)
    traffic_series = TrafficGenerator(
        scenario,
        V0_CONFIG.network,
        seed=seed,
    ).generate_episode(seed=seed)
    mobility = MobilityModel(scenario, seed=seed)
    radio = RadioModel(scenario, V0_CONFIG.network, V0_CONFIG.qos, seed=seed)
    energy = EnergyModel(scenario, V0_CONFIG.energy, V0_CONFIG.reward)
    reward_fn = V0RewardFunction(V0_CONFIG.reward, V0_CONFIG.qos)

    first_snapshot = traffic_series.get_step(0)
    user_state = mobility.reset(active_count=first_snapshot.ue_count, seed=seed)
    previous_action: DecodedAction | None = None

    total_energy_w = 0.0
    total_energy_saving_w = 0.0
    total_drop_rate = 0.0
    total_reward = 0.0
    max_latency_ms = 0.0

    print("V0 smoke run")
    print(f"scenario={scenario['name']} steps={steps} actions={action_mapping.size}")
    print(
        "step action mode power load ue prb latency_ms drop energy_w saving_w reward qos_pen switch_pen"
    )

    for step in range(steps):
        traffic = traffic_series.get_step(step)
        action = static_v0_policy(action_mapping, traffic.traffic_load)
        user_state = mobility.step(
            active_count=traffic.ue_count,
            mobility_event=traffic.mobility_event,
        )
        radio_result = radio.evaluate(
            layout=mobility.layout,
            user_state=user_state,
            power_level=action.power_level,
            traffic_load=traffic.traffic_load,
            traffic_demand_bps=traffic.traffic_demand_bps,
        )
        energy_metrics = energy.evaluate(
            action=action,
            traffic_load=traffic.traffic_load,
            step=step,
            previous_action=previous_action,
        )
        reward = reward_fn.evaluate(radio_result.metrics, energy_metrics)

        previous_action = action
        total_energy_w += energy_metrics.consumption_power_w
        total_energy_saving_w += energy_metrics.energy_saving_w
        total_drop_rate += radio_result.drop_rate
        total_reward += reward.reward
        max_latency_ms = max(max_latency_ms, radio_result.metrics.latency_ms)

        print(
            f"{step:>4} "
            f"{action.action_index:>6} "
            f"{action.operation_mode.name:<11} "
            f"{action.power_level:>4.1f} "
            f"{traffic.traffic_load:>4.2f} "
            f"{traffic.ue_count:>3} "
            f"{radio_result.metrics.prb_usage:>4.2f} "
            f"{radio_result.metrics.latency_ms:>10.2f} "
            f"{radio_result.drop_rate:>4.2f} "
            f"{energy_metrics.consumption_power_w:>8.2f} "
            f"{energy_metrics.energy_saving_w:>8.2f} "
            f"{reward.reward:>6.2f} "
            f"{reward.qos_violation_penalty:>7.2f} "
            f"{reward.switching_penalty:>10.2f}"
        )

    avg_energy_w = total_energy_w / steps
    avg_saving_w = total_energy_saving_w / steps
    avg_drop_rate = total_drop_rate / steps
    avg_reward = total_reward / steps

    print("summary")
    print(f"avg_energy_w={avg_energy_w:.2f}")
    print(f"avg_energy_saving_w={avg_saving_w:.2f}")
    print(f"avg_drop_rate={avg_drop_rate:.3f}")
    print(f"avg_reward={avg_reward:.3f}")
    print(f"max_latency_ms={max_latency_ms:.2f}")
    print("smoke_v0=pass")


if __name__ == "__main__":
    main()
