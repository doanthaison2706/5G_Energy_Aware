"""M10 evaluation framework for V0 baseline and readiness checks.

This module does not train PPO and does not execute the M9.2 pipeline. It
establishes the deterministic evaluation contract that a future frozen-core PPO
checkpoint must use.
"""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
import importlib.metadata
import json
from pathlib import Path
import subprocess
from typing import Callable

import numpy as np

from simulation_ai.actions import ActionMapping, DecodedAction, attach_action_trace
from simulation_ai.baselines import (
    BalancedModePolicy,
    GreenModePolicy,
    PerformanceModePolicy,
    RuleBasedTrafficPolicy,
)
from simulation_ai.config import V0_CONFIG
from simulation_ai.scenarios import load_scenario
from simulation_ai.simulator import V0Simulator, V0SimulatorState


Policy = Callable[[np.ndarray, V0SimulatorState], DecodedAction]


@dataclass(frozen=True)
class M10PolicyMetrics:
    """Aggregate evaluation metrics for one policy across fixed seeds."""

    policy_name: str
    policy_category: str
    seeds: tuple[int, ...]
    mean_episode_reward: float
    std_episode_reward: float
    avg_energy_consumption_w: float
    avg_energy_saving_w: float
    avg_drop_call_risk: float
    max_latency_ms: float
    qos_violation_rate: float
    switching_rate: float
    unique_actions: int
    action_distribution: dict[int, int]


@dataclass(frozen=True)
class M10EvaluationReport:
    """Static/readiness evidence produced before official PPO comparison."""

    scenario: str
    scenario_id: str
    simulation_config_version: str
    telecom_core_version: str
    dependency_versions: dict[str, str]
    source_revision: str | None
    source_dirty: bool
    seeds: tuple[int, ...]
    policies: tuple[M10PolicyMetrics, ...]
    best_fixed_action: int
    best_fixed_reward: float
    rule_based_reward: float
    reactive_value_demonstrated: bool
    power_qos_tradeoff_detected: bool
    operation_mode_dominance_detected: bool
    official_ppo_evaluation_complete: bool = False


def evaluate_m10_readiness(
    scenario: str = "indoor_hotspot",
    seeds: tuple[int, ...] = (10_001, 10_002, 10_003, 10_004, 10_005),
) -> M10EvaluationReport:
    """Evaluate fixed actions and M8 baselines without running M9.2."""

    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("M10 evaluation seeds must be non-empty and unique")

    normalized_scenario = load_scenario(scenario)
    action_mapping = ActionMapping.from_config(V0_CONFIG.action)
    named_factories: tuple[tuple[str, str, Callable[[], Policy]], ...] = (
        ("performance", "m8_baseline", lambda: PerformanceModePolicy(action_mapping)),
        ("balanced", "m8_baseline", lambda: BalancedModePolicy(action_mapping)),
        ("green", "m8_baseline", lambda: GreenModePolicy(action_mapping)),
        ("rule_based", "m8_baseline", lambda: RuleBasedTrafficPolicy(action_mapping)),
    )

    results = [
        _evaluate_policy_factory(scenario, seeds, name, category, factory)
        for name, category, factory in named_factories
    ]
    fixed_results = [
        _evaluate_policy_factory(
            scenario,
            seeds,
            f"fixed_action_{action_index}",
            "fixed_action_sweep",
            lambda action_index=action_index: (
                lambda _observation, _state: action_mapping.decode(action_index)
            ),
        )
        for action_index in range(action_mapping.size)
    ]
    results.extend(fixed_results)

    best_fixed = max(fixed_results, key=lambda result: result.mean_episode_reward)
    rule_based = next(result for result in results if result.policy_name == "rule_based")
    low_power = next(result for result in results if result.policy_name == "fixed_action_11")
    high_power = next(result for result in results if result.policy_name == "fixed_action_26")
    power_qos_tradeoff = (
        low_power.avg_energy_consumption_w < high_power.avg_energy_consumption_w
        and (
            low_power.avg_drop_call_risk > high_power.avg_drop_call_risk
            or low_power.max_latency_ms > high_power.max_latency_ms
        )
    )
    mode_dominance = _detect_operation_mode_dominance(fixed_results)

    return M10EvaluationReport(
        scenario=scenario,
        scenario_id=str(normalized_scenario["scenario_id"]),
        simulation_config_version=V0_CONFIG.version,
        telecom_core_version=V0_CONFIG.telecom_core_version,
        dependency_versions=_dependency_versions(),
        source_revision=_git_commit(),
        source_dirty=_git_dirty(),
        seeds=seeds,
        policies=tuple(results),
        best_fixed_action=int(best_fixed.policy_name.rsplit("_", 1)[1]),
        best_fixed_reward=best_fixed.mean_episode_reward,
        rule_based_reward=rule_based.mean_episode_reward,
        reactive_value_demonstrated=(
            rule_based.mean_episode_reward > best_fixed.mean_episode_reward
        ),
        power_qos_tradeoff_detected=power_qos_tradeoff,
        operation_mode_dominance_detected=mode_dominance,
    )


def write_m10_report(
    report: M10EvaluationReport,
    output_dir: str | Path = "artifacts/m10",
) -> tuple[Path, Path]:
    """Write a JSON summary and policy-level CSV for one M10 readiness run."""

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / "m10_readiness.json"
    csv_path = output / "m10_policy_metrics.csv"

    payload = asdict(report)
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")

    rows = []
    for policy in report.policies:
        row = asdict(policy)
        row["seeds"] = json.dumps(policy.seeds)
        row["action_distribution"] = json.dumps(policy.action_distribution, sort_keys=True)
        rows.append(row)
    with csv_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return json_path, csv_path


def _evaluate_policy_factory(
    scenario: str,
    seeds: tuple[int, ...],
    policy_name: str,
    policy_category: str,
    factory: Callable[[], Policy],
) -> M10PolicyMetrics:
    episode_rewards: list[float] = []
    energy = saving = drop = 0.0
    max_latency = 0.0
    qos_steps = switching_steps = total_steps = 0
    actions: dict[int, int] = {}

    for seed in seeds:
        simulator = V0Simulator(scenario, seed=seed)
        observation = simulator.reset(seed=seed)
        mapping = ActionMapping.from_config(simulator.config.action)
        applied_action = mapping.decode(
            mapping.encode(
                simulator.initial_control.power_ratio,
                simulator.initial_control.energy_profile,
            )
        )
        policy = factory()
        episode_reward = 0.0
        while True:
            assert simulator.current_state is not None
            action = policy(observation.copy(), simulator.current_state)
            result = simulator.step(action.as_core_control())
            attach_action_trace(
                result.info,
                requested_action=action,
                applied_action=applied_action,
            )
            applied_action = action
            network = result.info["network_metrics"]
            energy_info = result.info["energy_metrics"]
            reward_info = result.info["reward"]
            episode_reward += result.reward
            energy += float(energy_info["consumption_power_w"])
            saving += float(energy_info["energy_saving_w"])
            drop += float(network["drop_call_risk"])
            max_latency = max(max_latency, float(network["latency_ms"]))
            qos_steps += int(reward_info["qos_violation_penalty"] > 0.0)
            switching_steps += int(reward_info["switching_penalty"] > 0.0)
            assert action.action_index is not None
            actions[action.action_index] = actions.get(action.action_index, 0) + 1
            total_steps += 1
            observation = result.observation
            if result.done:
                break
        episode_rewards.append(episode_reward)

    rewards = np.asarray(episode_rewards, dtype=float)
    return M10PolicyMetrics(
        policy_name=policy_name,
        policy_category=policy_category,
        seeds=seeds,
        mean_episode_reward=float(np.mean(rewards)),
        std_episode_reward=float(np.std(rewards)),
        avg_energy_consumption_w=energy / total_steps,
        avg_energy_saving_w=saving / total_steps,
        avg_drop_call_risk=drop / total_steps,
        max_latency_ms=max_latency,
        qos_violation_rate=qos_steps / total_steps,
        switching_rate=switching_steps / total_steps,
        unique_actions=len(actions),
        action_distribution=actions,
    )


def _detect_operation_mode_dominance(fixed_results: list[M10PolicyMetrics]) -> bool:
    by_action = {
        int(result.policy_name.rsplit("_", 1)[1]): result
        for result in fixed_results
    }
    # For every non-zero power level, GREEN currently has identical telecom QoS
    # and lower modeled energy than the other modes. M10 reports this explicitly.
    for power_index in range(1, 11):
        performance = by_action[power_index * 3]
        balanced = by_action[power_index * 3 + 1]
        green = by_action[power_index * 3 + 2]
        if not (
            green.avg_energy_consumption_w < balanced.avg_energy_consumption_w
            < performance.avg_energy_consumption_w
            and np.isclose(green.avg_drop_call_risk, balanced.avg_drop_call_risk)
            and np.isclose(balanced.avg_drop_call_risk, performance.avg_drop_call_risk)
            and np.isclose(green.max_latency_ms, balanced.max_latency_ms)
            and np.isclose(balanced.max_latency_ms, performance.max_latency_ms)
        ):
            return False
    return True


def _dependency_versions() -> dict[str, str]:
    """Pin runtime packages used by the evaluation artifact."""

    packages = ("stable-baselines3", "gymnasium", "numpy", "torch")
    return {package: importlib.metadata.version(package) for package in packages}


def _git_commit() -> str | None:
    """Return the source revision used to create the report, when available."""

    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


def _git_dirty() -> bool:
    """Report whether uncommitted source changes are present."""

    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return False
    return bool(result.stdout.strip())
