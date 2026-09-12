"""Experiment-layer policy rollouts over the Telecom Core API."""

from __future__ import annotations

from typing import Callable

import numpy as np

from simulation_ai.actions import ActionMapping, DecodedAction, attach_action_trace
from simulation_ai.simulator import V0EpisodeSummary, V0Simulator, V0SimulatorState


DecodedPolicy = Callable[[np.ndarray, V0SimulatorState], DecodedAction]


def run_policy(
    simulator: V0Simulator,
    policy: DecodedPolicy,
    *,
    max_steps: int | None = None,
    seed: int | None = None,
) -> V0EpisodeSummary:
    """Run an experiment policy without exposing a discrete API to the core."""

    observation = simulator.reset(seed=seed)
    action_mapping = ActionMapping.from_config(simulator.config.action)
    applied_action = action_mapping.decode(
        action_mapping.encode(
            simulator.initial_control.power_ratio,
            simulator.initial_control.energy_profile,
        )
    )
    total_reward = total_energy_w = total_energy_saving_w = total_drop_rate = 0.0
    max_latency_ms = 0.0
    steps = 0

    while True:
        assert simulator.current_state is not None
        requested_action = policy(observation.copy(), simulator.current_state)
        if not isinstance(requested_action, DecodedAction):
            raise TypeError("experiment policies must return DecodedAction")
        result = simulator.step(requested_action.as_core_control())
        attach_action_trace(
            result.info,
            requested_action=requested_action,
            applied_action=applied_action,
        )
        applied_action = requested_action
        metrics = result.info["network_metrics"]
        energy = result.info["energy_metrics"]
        total_reward += result.reward
        total_energy_w += energy["consumption_power_w"]
        total_energy_saving_w += energy["energy_saving_w"]
        total_drop_rate += metrics["drop_call_risk"]
        max_latency_ms = max(max_latency_ms, metrics["latency_ms"])
        steps += 1
        observation = result.observation
        if result.done or (max_steps is not None and steps >= max_steps):
            break

    return V0EpisodeSummary(
        steps=steps,
        total_reward=total_reward,
        avg_reward=total_reward / max(steps, 1),
        avg_energy_w=total_energy_w / max(steps, 1),
        avg_energy_saving_w=total_energy_saving_w / max(steps, 1),
        avg_drop_rate=total_drop_rate / max(steps, 1),
        max_latency_ms=max_latency_ms,
    )
