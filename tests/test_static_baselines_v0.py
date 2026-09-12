"""Test cho các policy baseline tĩnh của M8."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from simulation_ai.actions import ActionMapping, DecodedAction
from simulation_ai.baselines import BaselinePolicy, StaticBaselinePolicy
from simulation_ai.baselines import (
    BalancedModePolicy,
    GreenModePolicy,
    PerformanceModePolicy,
    RuleBasedTrafficPolicy,
)
from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.evaluation import run_policy
from simulation_ai.simulator import V0Simulator, V0SimulatorState
from scripts.run_static_baselines import run_baselines


class DummyPolicy(StaticBaselinePolicy):
    name = "dummy"

    def __call__(self, observation: np.ndarray, state: V0SimulatorState) -> DecodedAction:
        return self.action_mapping.decode(0)


def make_action_mapping() -> ActionMapping:
    return ActionMapping.from_config(V0_CONFIG.action)


def test_m8_baseline_policy_interface_is_callable() -> None:
    """M8.1: interface policy baseline có thể gọi được."""

    simulator = V0Simulator("indoor_hotspot", seed=42)
    observation = simulator.reset(seed=42)
    assert simulator.current_state is not None

    policy: BaselinePolicy = DummyPolicy(make_action_mapping())

    assert policy(observation, simulator.current_state).action_index == 0


def test_m8_static_baseline_base_requires_implementation() -> None:
    """M8.1: lớp nền static vẫn bắt subclass tự implement."""

    simulator = V0Simulator("indoor_hotspot", seed=42)
    observation = simulator.reset(seed=42)
    assert simulator.current_state is not None

    policy = StaticBaselinePolicy(make_action_mapping())

    with pytest.raises(NotImplementedError):
        policy(observation, simulator.current_state)


@pytest.mark.parametrize(
    ("policy_cls", "expected_power", "expected_mode"),
    (
        (PerformanceModePolicy, 1.0, OperationMode.PERFORMANCE),
        (BalancedModePolicy, 0.8, OperationMode.BALANCED),
        (GreenModePolicy, 0.5, OperationMode.GREEN),
    ),
)
def test_m8_fixed_policies_select_expected_actions(
    policy_cls: type[StaticBaselinePolicy],
    expected_power: float,
    expected_mode: OperationMode,
) -> None:
    """M8.2: mapping action của các fixed static baseline."""

    simulator = V0Simulator("indoor_hotspot", seed=42)
    observation = simulator.reset(seed=42)
    assert simulator.current_state is not None

    policy = policy_cls(make_action_mapping())
    action = policy(observation, simulator.current_state)

    assert action.power_level == expected_power
    assert action.operation_mode == expected_mode


@pytest.mark.parametrize(
    "policy_cls",
    (PerformanceModePolicy, BalancedModePolicy, GreenModePolicy),
)
def test_m8_fixed_policies_run_full_episode(
    policy_cls: type[StaticBaselinePolicy],
) -> None:
    """M8.2: fixed static baseline chạy được hết episode simulator."""

    simulator = V0Simulator("indoor_hotspot", seed=42)
    summary = run_policy(simulator, policy_cls(make_action_mapping()), seed=42)

    assert summary.steps == simulator.episode_steps
    assert np.isfinite(summary.total_reward)
    assert np.isfinite(summary.avg_reward)
    assert summary.avg_energy_w > 0.0
    assert summary.avg_energy_saving_w >= 0.0
    assert 0.0 <= summary.avg_drop_rate <= 1.0
    assert summary.max_latency_ms > 0.0


@pytest.mark.parametrize(
    ("traffic_load", "expected_power", "expected_mode"),
    (
        (0.20, 0.5, OperationMode.GREEN),
        (0.50, 0.7, OperationMode.GREEN),
        (0.74, 0.7, OperationMode.GREEN),
        (0.75, 1.0, OperationMode.GREEN),
        (0.95, 1.0, OperationMode.GREEN),
    ),
)
def test_m8_rule_based_policy_selects_expected_actions(
    traffic_load: float,
    expected_power: float,
    expected_mode: OperationMode,
) -> None:
    """M8.3: baseline rule-based đi theo các ngưỡng traffic."""

    simulator = V0Simulator("indoor_hotspot", seed=42)
    observation = simulator.reset(seed=42)
    assert simulator.current_state is not None

    state = simulator.current_state
    # Chỉ patch traffic_load để test đúng logic threshold, không phụ thuộc series thật.
    patched_traffic = replace(state.traffic, traffic_load=traffic_load)
    patched_state = replace(state, traffic=patched_traffic)

    policy = RuleBasedTrafficPolicy(make_action_mapping())
    action = policy(observation, patched_state)

    assert action.power_level == expected_power
    assert action.operation_mode == expected_mode


def test_m8_rule_based_policy_validates_threshold_order() -> None:
    """M8.3: baseline rule-based từ chối thứ tự threshold không hợp lệ."""

    with pytest.raises(ValueError):
        RuleBasedTrafficPolicy(high_traffic_threshold=0.4, medium_traffic_threshold=0.5)


def test_m8_rule_based_policy_runs_full_episode() -> None:
    """M8.3: baseline rule-based chạy được hết episode simulator."""

    simulator = V0Simulator("indoor_hotspot", seed=42)
    summary = run_policy(
        simulator,
        RuleBasedTrafficPolicy(make_action_mapping()),
        seed=42,
    )

    assert summary.steps == simulator.episode_steps
    assert np.isfinite(summary.total_reward)
    assert np.isfinite(summary.avg_reward)
    assert summary.avg_energy_w > 0.0
    assert summary.avg_energy_saving_w >= 0.0
    assert 0.0 <= summary.avg_drop_rate <= 1.0
    assert summary.max_latency_ms > 0.0


def test_m8_baseline_runner_generates_deterministic_metrics() -> None:
    """M8.4: runner baseline sinh metrics so sánh ổn định."""

    first = run_baselines(scenario="indoor_hotspot", seed=42)
    second = run_baselines(scenario="indoor_hotspot", seed=42)

    assert tuple(first) == ("performance", "balanced", "green", "rule_based")
    assert tuple(second) == tuple(first)

    for policy_name, summary in first.items():
        repeated = second[policy_name]
        assert summary.steps == 300
        assert summary.steps == repeated.steps
        assert summary.total_reward == pytest.approx(repeated.total_reward)
        assert summary.avg_reward == pytest.approx(repeated.avg_reward)
        assert summary.avg_energy_w == pytest.approx(repeated.avg_energy_w)
        assert summary.avg_energy_saving_w == pytest.approx(
            repeated.avg_energy_saving_w
        )
        assert summary.avg_drop_rate == pytest.approx(repeated.avg_drop_rate)
        assert summary.max_latency_ms == pytest.approx(repeated.max_latency_ms)


def test_m8_controlled_scenario_exposes_energy_qos_tradeoff() -> None:
    results = run_baselines(scenario="indoor_hotspot", seed=42)

    assert results["performance"].avg_energy_w > results["green"].avg_energy_w
    assert results["performance"].avg_drop_rate < results["green"].avg_drop_rate
    assert results["rule_based"].avg_reward > results["performance"].avg_reward
    assert results["rule_based"].avg_reward > results["green"].avg_reward
