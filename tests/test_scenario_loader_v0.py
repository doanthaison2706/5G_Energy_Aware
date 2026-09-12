"""Tests for V0 scenario normalization."""

from __future__ import annotations

from math import isclose

from simulation_ai.actions import ActionMapping
from simulation_ai.config import V0_CONFIG
from simulation_ai.scenarios import list_scenarios, load_scenario
from simulation_ai.simulator import V0Simulator


def assert_close(actual: float, expected: float) -> None:
    assert isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)


def test_indoor_hotspot_scenario_is_normalized() -> None:
    scenario = load_scenario("indoor_hotspot")

    assert scenario["scenario_id"] == "indoor_hotspot"
    assert scenario["num_sites"] == 12
    assert scenario["num_sectors"] == 1
    assert scenario["num_cells"] == 12
    assert scenario["episode_steps"] == 300
    assert scenario["length_m"] > 0.0
    assert scenario["width_m"] > 0.0

    assert_close(scenario["carrier_frequency_hz"], 4e9)
    assert_close(scenario["carrier_frequency_ghz"], 4.0)
    assert_close(scenario["system_bandwidth_hz"], 200e6)
    assert_close(scenario["ue_speed_mps"], 3.0 / 3.6)
    assert_close(scenario["drop_call_threshold"], 0.01)
    assert_close(scenario["latency_threshold_ms"], 50.0)
    assert_close(scenario["cpu_usage_threshold"], 0.90)
    assert_close(scenario["prb_usage_threshold"], 0.90)
    assert_close(scenario["min_tx_power_dbm"], 10.0)
    assert_close(scenario["max_tx_power_dbm"], 23.0)
    assert_close(scenario["idle_power_w"], 15.0)
    assert_close(scenario["max_power_w"], 50.0)


def test_all_scenarios_have_unique_immutable_ids_and_can_step() -> None:
    """P0 gate: every shipped profile loads, resets and executes one step."""

    scenario_names = list_scenarios()
    assert len(scenario_names) == 8

    scenario_ids = [load_scenario(name)["scenario_id"] for name in scenario_names]
    assert len(scenario_ids) == len(set(scenario_ids))
    assert "urban_macro_advanced" in scenario_ids

    for scenario_name in scenario_names:
        simulator = V0Simulator(scenario_name, seed=7)
        simulator.reset(seed=7)
        result = simulator.step(
            ActionMapping.from_config(V0_CONFIG.action).decode(0).as_core_control()
        )
        assert result.done is False
        assert result.info["step"] == 0
