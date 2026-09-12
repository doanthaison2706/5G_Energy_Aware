"""Discrete joint action mapping for BTS power and operation mode."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from simulation_ai.config import OPERATION_MODES, POWER_LEVELS, OperationMode


@dataclass(frozen=True)
class CoreControl:
    """Domain control consumed by the Telecom Core.

    This deliberately has no discrete action index.  RL wrappers may quantize
    it, but the core only receives the physical power ratio and the temporary
    V0 energy profile.  ``energy_profile`` remains until P1.5 removes the
    experiment-specific mode from the energy model.
    """

    power_ratio: float
    energy_profile: OperationMode

    def __post_init__(self) -> None:
        """Validate the domain command before it crosses into the core."""

        power_ratio = float(self.power_ratio)
        if not math.isfinite(power_ratio) or not 0.0 <= power_ratio <= 1.0:
            raise ValueError("power_ratio must be finite and in [0, 1]")
        object.__setattr__(self, "power_ratio", power_ratio)
        object.__setattr__(self, "energy_profile", OperationMode(self.energy_profile))

    def as_previous_action_state(self) -> tuple[float, float]:
        """Return the V0 control fields exposed in ``PreviousAction_t``."""

        return self.power_ratio, float(self.energy_profile)


@dataclass(frozen=True)
class DecodedAction:
    """Decoded representation of one discrete action index."""

    action_index: int
    power_level: float
    operation_mode: OperationMode
    power_level_index: int
    operation_mode_index: int

    def as_previous_action_state(self) -> tuple[float, float]:
        """Return [PowerLevel, OperationModeIndex] for PreviousAction_t."""

        return self.as_core_control().as_previous_action_state()

    def as_core_control(self) -> CoreControl:
        """Translate the V0 discrete-wrapper action into a core command."""

        return CoreControl(
            power_ratio=self.power_level,
            energy_profile=self.operation_mode,
        )


def action_info(action: DecodedAction) -> dict[str, Any]:
    """Serialize wrapper metadata for reproducible experiment traces."""

    return {
        "action_index": action.action_index,
        "power_level": action.power_level,
        "operation_mode": action.operation_mode.name,
        "operation_mode_index": action.operation_mode_index,
    }


def attach_action_trace(
    info: dict[str, Any],
    *,
    requested_action: DecodedAction,
    applied_action: DecodedAction,
) -> dict[str, Any]:
    """Add discrete request/applied metadata outside the Telecom Core.

    The simulator returns domain-control metadata.  This helper is used by
    Gymnasium and experiment runners to add the discrete action trace without
    making the core depend on ``ActionMapping`` or an action index.
    """

    requested = action_info(requested_action)
    applied = action_info(applied_action)
    info["action"] = requested
    info["requested_action"] = requested
    info["applied_action"] = applied
    return info


class ActionMapping:
    """Map ActionIndex <-> discrete joint action [PowerLevel, OperationMode]."""

    def __init__(
        self,
        power_levels: tuple[float, ...] = POWER_LEVELS,
        operation_modes: tuple[OperationMode, ...] = OPERATION_MODES,
    ) -> None:
        self.power_levels = power_levels
        self.operation_modes = operation_modes

    @classmethod
    def from_config(cls, action_config: Any) -> "ActionMapping":
        return cls(
            power_levels=tuple(getattr(action_config, "power_levels", POWER_LEVELS)),
            operation_modes=tuple(getattr(action_config, "operation_modes", OPERATION_MODES)),
        )

    @property
    def size(self) -> int:
        return len(self.power_levels) * len(self.operation_modes)

    def decode(self, action_index: int) -> DecodedAction:
        action_index = int(action_index)
        if not 0 <= action_index < self.size:
            raise ValueError(
                f"action_index must be in [0, {self.size - 1}], got {action_index}"
            )

        power_level_index, operation_mode_index = divmod(
            action_index, len(self.operation_modes)
        )
        return DecodedAction(
            action_index=action_index,
            power_level=self.power_levels[power_level_index],
            operation_mode=self.operation_modes[operation_mode_index],
            power_level_index=power_level_index,
            operation_mode_index=operation_mode_index,
        )

    def encode(self, power_level: float, operation_mode: OperationMode | int) -> int:
        rounded_power = round(float(power_level), 1)
        if rounded_power not in self.power_levels:
            raise ValueError(f"Unsupported power_level: {power_level}")

        mode = OperationMode(operation_mode)
        if mode not in self.operation_modes:
            raise ValueError(f"Unsupported operation_mode: {operation_mode}")

        power_level_index = self.power_levels.index(rounded_power)
        operation_mode_index = self.operation_modes.index(mode)
        return power_level_index * len(self.operation_modes) + operation_mode_index

    def normalize_index(self, action_index: int) -> int:
        """Clip action index into the valid discrete range."""

        return max(0, min(int(action_index), self.size - 1))
