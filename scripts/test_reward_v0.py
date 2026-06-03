"""Deterministic checks for the V0 reward function.

Run from the repository root:
    python3 scripts/test_reward_v0.py
"""

from __future__ import annotations

from math import isclose
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.energy import EnergyMetrics
from simulation_ai.network import NetworkMetrics
from simulation_ai.reward import V0RewardFunction
from simulation_ai.scenarios import load_scenario
from simulation_ai.config import V0_CONFIG


def make_network_metrics(
    *,
    latency_ms: float = 40.0,
    drop_call_risk: float = 0.0,
    prb_usage: float = 0.50,
    cpu_usage: float = 0.40,
) -> NetworkMetrics:
    return NetworkMetrics(
        prb_usage=prb_usage,
        cpu_usage=cpu_usage,
        rsrp_dbm=-80.0,
        sinr_linear=10.0,
        latency_ms=latency_ms,
        traffic_load=0.50,
        drop_call_risk=drop_call_risk,
    )


def make_energy_metrics(
    *,
    normalized_energy_saving: float = 0.30,
    switching_penalty: float = 0.0,
) -> EnergyMetrics:
    return EnergyMetrics(
        baseline_power_w=600.0,
        consumption_power_w=420.0,
        energy_saving_w=180.0,
        normalized_energy_saving=normalized_energy_saving,
        solar_power_available_w=100.0,
        solar_utilization_w=100.0,
        grid_power_w=320.0,
        grid_cost=0.0,
        carbon_emission_kg=0.0,
        switching_penalty=switching_penalty,
        time_of_day=0.25,
    )


def assert_close(actual: float, expected: float) -> None:
    assert isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9), (
        f"expected {expected}, got {actual}"
    )


def main() -> None:
    scenario = load_scenario("indoor_hotspot")
    reward_fn = V0RewardFunction(V0_CONFIG.reward, scenario)

    clean = reward_fn.evaluate(make_network_metrics(), make_energy_metrics())
    assert_close(clean.energy_saving_term, 0.30)
    assert_close(clean.qos_violation_penalty, 0.0)
    assert_close(clean.switching_penalty, 0.0)
    assert_close(clean.reward, 0.30)

    qos_bad = reward_fn.evaluate(
        make_network_metrics(
            latency_ms=70.0,
            drop_call_risk=0.03,
            prb_usage=0.95,
            cpu_usage=0.92,
        ),
        make_energy_metrics(),
    )
    expected_qos_penalty = 0.20 + 2.00 + 0.50 + 0.20
    expected_reward = 0.30 - 2.0 * expected_qos_penalty
    assert_close(qos_bad.latency_violation, 0.20)
    assert_close(qos_bad.drop_call_violation, 2.00)
    assert_close(qos_bad.prb_usage_violation, 0.50)
    assert_close(qos_bad.cpu_usage_violation, 0.20)
    assert_close(qos_bad.qos_violation_penalty, expected_qos_penalty)
    assert_close(qos_bad.reward, expected_reward)

    switched = reward_fn.evaluate(
        make_network_metrics(),
        make_energy_metrics(switching_penalty=1.5),
    )
    assert_close(switched.reward, 0.30 - 0.1 * 1.5)

    clipped_energy = reward_fn.evaluate(
        make_network_metrics(),
        make_energy_metrics(normalized_energy_saving=1.5),
    )
    assert_close(clipped_energy.energy_saving_term, 1.0)

    print("reward_v0=pass")
    print(f"clean_reward={clean.reward:.3f}")
    print(f"qos_bad_reward={qos_bad.reward:.3f}")
    print(f"switched_reward={switched.reward:.3f}")


if __name__ == "__main__":
    main()
