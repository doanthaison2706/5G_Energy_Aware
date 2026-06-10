"""V0 reward function for energy-aware BTS control."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from simulation_ai.energy import EnergyMetrics
from simulation_ai.network import NetworkMetrics


@dataclass(frozen=True)
class RewardBreakdown:
    """Reward value and normalized component breakdown for one timestep."""

    reward: float
    energy_saving_term: float
    qos_violation_penalty: float
    switching_penalty: float
    latency_violation: float
    drop_call_violation: float
    prb_usage_violation: float
    cpu_usage_violation: float


class V0RewardFunction:
    """Minimal V0 reward: energy saving minus QoS and switching penalties."""

    def __init__(self, reward_config: Any, qos_config: Any) -> None:
        self.reward_config = reward_config
        self.qos_config = qos_config

        self.alpha = float(self._get_reward("alpha_energy_saving", 1.0))
        self.beta = float(self._get_reward("beta_qos_penalty", 2.0))
        self.gamma = float(self._get_reward("gamma_switching_penalty", 0.1))
        self.qos_penalty_cap = float(self._get_reward("qos_penalty_cap", 5.0))
        self.latency_scale_ms = float(self._get_reward("latency_penalty_scale_ms", 100.0))

        self.latency_threshold_ms = float(self._get_qos("latency_threshold_ms", 50.0))
        self.drop_call_threshold = float(self._get_qos("drop_call_threshold", 0.01))
        self.prb_usage_threshold = float(self._get_qos("prb_usage_threshold", 0.90))
        self.cpu_usage_threshold = float(self._get_qos("cpu_usage_threshold", 0.90))

    def evaluate(
        self,
        network_metrics: NetworkMetrics,
        energy_metrics: EnergyMetrics,
    ) -> RewardBreakdown:
        """Calculate V0 reward from current network and energy metrics."""

        energy_saving_term = float(
            np.clip(energy_metrics.normalized_energy_saving, 0.0, 1.0)
        )
        latency_violation = self._positive_margin(
            network_metrics.latency_ms,
            self.latency_threshold_ms,
            self.latency_scale_ms,
        )
        drop_call_violation = self._positive_margin(
            network_metrics.drop_call_risk,
            self.drop_call_threshold,
            max(self.drop_call_threshold, 1e-6),
        )
        prb_usage_violation = self._positive_margin(
            network_metrics.prb_usage,
            self.prb_usage_threshold,
            max(1.0 - self.prb_usage_threshold, 1e-6),
        )
        cpu_usage_violation = self._positive_margin(
            network_metrics.cpu_usage,
            self.cpu_usage_threshold,
            max(1.0 - self.cpu_usage_threshold, 1e-6),
        )
        qos_violation_penalty = float(
            np.clip(
                latency_violation
                + drop_call_violation
                + prb_usage_violation
                + cpu_usage_violation,
                0.0,
                self.qos_penalty_cap,
            )
        )
        switching_penalty = float(max(0.0, energy_metrics.switching_penalty))
        reward = (
            self.alpha * energy_saving_term
            - self.beta * qos_violation_penalty
            - self.gamma * switching_penalty
        )

        return RewardBreakdown(
            reward=float(reward),
            energy_saving_term=energy_saving_term,
            qos_violation_penalty=qos_violation_penalty,
            switching_penalty=switching_penalty,
            latency_violation=latency_violation,
            drop_call_violation=drop_call_violation,
            prb_usage_violation=prb_usage_violation,
            cpu_usage_violation=cpu_usage_violation,
        )

    @staticmethod
    def _positive_margin(value: float, threshold: float, scale: float) -> float:
        return float(max(0.0, value - threshold) / max(scale, 1e-6))

    def _get_reward(self, name: str, default: Any) -> Any:
        if isinstance(self.reward_config, dict):
            return self.reward_config.get(name, default)
        return getattr(self.reward_config, name, default)

    def _get_qos(self, name: str, default: Any) -> Any:
        if isinstance(self.qos_config, dict):
            return self.qos_config.get(name, default)
        return getattr(self.qos_config, name, default)
