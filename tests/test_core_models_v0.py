"""Focused M2 regression tests for independent V0 core modules."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from simulation_ai.actions import ActionMapping, CoreControl
from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.energy import EnergyModel
from simulation_ai.mobility import MobilityModel
from simulation_ai.network import RadioModel
from simulation_ai.scenarios import load_scenario
from simulation_ai.traffic import TrafficGenerator


def test_action_mapping_round_trips_entire_v0_space() -> None:
    mapping = ActionMapping.from_config(V0_CONFIG.action)

    for action_index in range(mapping.size):
        decoded = mapping.decode(action_index)
        assert mapping.encode(decoded.power_level, decoded.operation_mode) == action_index


def test_core_control_validates_domain_fields() -> None:
    with pytest.raises(ValueError, match="power_ratio"):
        CoreControl(power_ratio=1.1, energy_profile=OperationMode.GREEN)

    with pytest.raises(ValueError, match="power_ratio"):
        CoreControl(power_ratio=float("nan"), energy_profile=OperationMode.GREEN)

    control = CoreControl(power_ratio=0.4, energy_profile=OperationMode.BALANCED)
    assert control.power_ratio == pytest.approx(0.4)
    assert control.energy_profile == OperationMode.BALANCED


def test_traffic_episode_is_reproducible_and_exposes_future_window() -> None:
    scenario = load_scenario("indoor_hotspot")
    first = TrafficGenerator(scenario, seed=42).generate_episode(seed=42)
    second = TrafficGenerator(scenario, seed=42).generate_episode(seed=42)

    np.testing.assert_allclose(first.traffic_load, second.traffic_load)
    np.testing.assert_array_equal(first.ue_count, second.ue_count)
    assert first.future_load_window(0, 4).shape == (4,)
    assert np.all(np.isfinite(first.future_load_window(first.episode_steps - 1, 4)))


def test_mobility_supports_zero_active_ues_and_keeps_positions_in_bounds() -> None:
    scenario = load_scenario("indoor_hotspot")
    mobility = MobilityModel(scenario, seed=42)

    empty = mobility.reset(active_count=0, seed=42)
    assert empty.active_count == 0

    moved = mobility.step(active_count=scenario["num_ues"], mobility_event="crowd_surge")
    assert np.all((0.0 <= moved.positions_m[:, 0]) & (moved.positions_m[:, 0] <= scenario["length_m"]))
    assert np.all((0.0 <= moved.positions_m[:, 1]) & (moved.positions_m[:, 1] <= scenario["width_m"]))


def test_higher_power_improves_capacity_and_qos_for_same_radio_draws() -> None:
    scenario = load_scenario("indoor_hotspot")
    mobility = MobilityModel(scenario, seed=42)
    users = mobility.reset(active_count=scenario["num_ues"], seed=42)

    low = RadioModel(scenario, V0_CONFIG.network, seed=7).evaluate(
        mobility.layout,
        users,
        power_level=0.3,
        traffic_load=0.8,
        traffic_demand_bps=500e6,
    )
    high = RadioModel(scenario, V0_CONFIG.network, seed=7).evaluate(
        mobility.layout,
        users,
        power_level=0.8,
        traffic_load=0.8,
        traffic_demand_bps=500e6,
    )

    assert np.mean(high.capacity_bps_per_ue) > np.mean(low.capacity_bps_per_ue)
    assert high.metrics.prb_usage < low.metrics.prb_usage
    assert high.metrics.latency_ms < low.metrics.latency_ms
    assert high.drop_rate <= low.drop_rate


def test_radio_model_rejects_invalid_minimum_capacity_factor() -> None:
    scenario = load_scenario("indoor_hotspot")
    invalid_network = replace(V0_CONFIG.network, minimum_power_capacity_factor=1.1)

    with pytest.raises(ValueError, match="minimum_power_capacity_factor"):
        RadioModel(scenario, invalid_network, seed=7)


def test_energy_model_preserves_power_and_mode_ordering() -> None:
    scenario = load_scenario("indoor_hotspot")
    mapping = ActionMapping.from_config(V0_CONFIG.action)
    energy = EnergyModel(scenario, V0_CONFIG.energy, V0_CONFIG.reward)

    low_green = energy.evaluate(
        mapping.decode(mapping.encode(0.5, OperationMode.GREEN)).as_core_control(), 0.5, 0
    )
    high_green = energy.evaluate(
        mapping.decode(mapping.encode(0.8, OperationMode.GREEN)).as_core_control(), 0.5, 0
    )
    high_performance = energy.evaluate(
        mapping.decode(mapping.encode(0.8, OperationMode.PERFORMANCE)).as_core_control(),
        0.5,
        0,
    )

    assert low_green.consumption_power_w < high_green.consumption_power_w
    assert high_green.consumption_power_w < high_performance.consumption_power_w
