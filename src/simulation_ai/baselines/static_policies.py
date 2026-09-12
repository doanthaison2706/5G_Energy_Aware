"""Các policy baseline tĩnh dùng để đánh giá simulator V0."""

from __future__ import annotations

from typing import Protocol

import numpy as np

from simulation_ai.actions import ActionMapping, DecodedAction
from simulation_ai.config import OperationMode, V0_CONFIG
from simulation_ai.simulator import V0SimulatorState


class BaselinePolicy(Protocol):
    """Hợp đồng callable mà experiment-layer rollout có thể chạy."""

    def __call__(self, observation: np.ndarray, state: V0SimulatorState) -> DecodedAction:
        """Trả về action đã giải mã cho simulator boundary."""


class StaticBaselinePolicy:
    """Lớp nền cho các baseline tĩnh, deterministic của V0."""

    name: str = "static"

    def __init__(self, action_mapping: ActionMapping | None = None) -> None:
        self.action_mapping = action_mapping or ActionMapping.from_config(V0_CONFIG.action)

    def __call__(self, observation: np.ndarray, state: V0SimulatorState) -> DecodedAction:
        raise NotImplementedError


class FixedActionPolicy(StaticBaselinePolicy):
    """Baseline luôn trả về một action rời rạc đã cấu hình sẵn."""

    power_level: float = 1.0
    operation_mode: OperationMode = OperationMode.PERFORMANCE

    def __call__(self, observation: np.ndarray, state: V0SimulatorState) -> DecodedAction:
        return self.action_mapping.decode(
            self.action_mapping.encode(self.power_level, self.operation_mode)
        )


class PerformanceModePolicy(FixedActionPolicy):
    """Luôn tối đa hóa hiệu năng radio."""

    name = "performance"
    power_level = 1.0
    operation_mode = OperationMode.PERFORMANCE


class BalancedModePolicy(FixedActionPolicy):
    """Luôn dùng mức công suất và mode cân bằng."""

    name = "balanced"
    power_level = 0.8
    operation_mode = OperationMode.BALANCED


class GreenModePolicy(FixedActionPolicy):
    """Luôn ưu tiên tiết kiệm năng lượng."""

    name = "green"
    power_level = 0.5
    operation_mode = OperationMode.GREEN


class RuleBasedTrafficPolicy(StaticBaselinePolicy):
    """Baseline heuristic điều chỉnh theo mức tải traffic của V0."""

    name = "rule_based"

    def __init__(
        self,
        action_mapping: ActionMapping | None = None,
        high_traffic_threshold: float = 0.75,
        medium_traffic_threshold: float = 0.50,
    ) -> None:
        super().__init__(action_mapping)
        if not 0.0 <= medium_traffic_threshold <= high_traffic_threshold <= 1.0:
            raise ValueError(
                "traffic thresholds must satisfy "
                "0.0 <= medium <= high <= 1.0"
            )
        self.high_traffic_threshold = high_traffic_threshold
        self.medium_traffic_threshold = medium_traffic_threshold

    def __call__(self, observation: np.ndarray, state: V0SimulatorState) -> DecodedAction:
        traffic_load = state.traffic.traffic_load
        # Power level handles the current V0 QoS trade-off. OperationMode is an
        # energy abstraction, so the reward-aware heuristic keeps GREEN mode.
        if traffic_load >= self.high_traffic_threshold:
            return self.action_mapping.decode(
                self.action_mapping.encode(1.0, OperationMode.GREEN)
            )
        if traffic_load >= self.medium_traffic_threshold:
            return self.action_mapping.decode(
                self.action_mapping.encode(0.7, OperationMode.GREEN)
            )
        return self.action_mapping.decode(
            self.action_mapping.encode(0.5, OperationMode.GREEN)
        )
