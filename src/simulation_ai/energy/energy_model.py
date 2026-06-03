"""Energy model for BTS operation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from simulation_ai.actions import DecodedAction
from src.simulation_ai.config import OperationMode


@dataclass(frozen=True)
class EnergyMetrics:
    """Energy and sustainability metrics for one timestep."""

    baseline_power_w: float
    consumption_power_w: float
    energy_saving_w: float
    normalized_energy_saving: float
    solar_power_available_w: float
    solar_utilization_w: float
    grid_power_w: float
    grid_cost: float
    carbon_emission_kg: float
    switching_penalty: float
    time_of_day: float

    def as_energy_state(self) -> np.ndarray:
        """Return V0 EnergyState_t = [SolarPower_t, TimeOfDay_t]."""

        return np.array([self.solar_power_available_w, self.time_of_day], dtype=np.float32)


class EnergyModel:
    """Calculate BTS energy consumption and logging metrics."""

    MODE_DYNAMIC_MULTIPLIER = {
        OperationMode.PERFORMANCE: 1.00,
        OperationMode.BALANCED: 0.85,
        OperationMode.GREEN: 0.70,
    }
    MODE_BASE_MULTIPLIER = {
        OperationMode.PERFORMANCE: 1.00,
        OperationMode.BALANCED: 0.95,
        OperationMode.GREEN: 0.90,
    }

    def __init__(
        self,
        scenario_config: Any,
        energy_config: Any,
        reward_config: Any | None = None,
    ) -> None:
        self.scenario_config = scenario_config
        self.energy_config = energy_config
        self.reward_config = reward_config

        self.num_cells = int(
            self._get_scenario(
                "num_cells",
                self._get_scenario("numSites", 12)
                * self._get_scenario("numSectors", 1),
            )
        )
        self.time_step_s = float(self._get_scenario("time_step_s", self._get_scenario("timeStep", 1.0)))
        self.idle_power_w = float(self._get_energy("idle_power_w", self._get_scenario("idlePower", 15.0)))
        self.max_power_w = float(self._get_energy("max_power_w", self._get_scenario("basePower", 50.0)))
        self.solar_power_max_w = float(self._get_energy("solar_power_max_w", self.num_cells * self.max_power_w))
        self.grid_price_per_kwh = float(self._get_energy("grid_price_per_kwh", 0.0))
        self.carbon_intensity_kg_per_kwh = float(
            self._get_energy("carbon_intensity_kg_per_kwh", 0.0)
        )

    def evaluate(
        self,
        action: DecodedAction,
        traffic_load: float,
        step: int,
        previous_action: DecodedAction | None = None,
    ) -> EnergyMetrics:
        """Calculate energy metrics for one decoded action."""

        time_of_day = self.time_of_day(step)
        solar_power_available_w = self.solar_power_available_w(step)
        baseline_power_w = self.baseline_power_w()
        consumption_power_w = self.consumption_power_w(action, traffic_load)
        energy_saving_w = max(0.0, baseline_power_w - consumption_power_w)
        normalizer = self.num_cells * max(self.max_power_w - self.idle_power_w, 1e-6)
        normalized_energy_saving = float(np.clip(energy_saving_w / normalizer, 0.0, 1.0))

        solar_utilization_w = min(consumption_power_w, solar_power_available_w)
        grid_power_w = max(0.0, consumption_power_w - solar_utilization_w)
        grid_energy_kwh = grid_power_w * self.time_step_s / 3_600_000.0
        grid_cost = grid_energy_kwh * self.grid_price_per_kwh
        carbon_emission_kg = grid_energy_kwh * self.carbon_intensity_kg_per_kwh
        switching_penalty = self.switching_penalty(action, previous_action)

        return EnergyMetrics(
            baseline_power_w=baseline_power_w,
            consumption_power_w=consumption_power_w,
            energy_saving_w=energy_saving_w,
            normalized_energy_saving=normalized_energy_saving,
            solar_power_available_w=solar_power_available_w,
            solar_utilization_w=solar_utilization_w,
            grid_power_w=grid_power_w,
            grid_cost=grid_cost,
            carbon_emission_kg=carbon_emission_kg,
            switching_penalty=switching_penalty,
            time_of_day=time_of_day,
        )

    def baseline_power_w(self) -> float:
        """Maximum-power Performance baseline from the environment spec."""

        return self.num_cells * self.max_power_w

    def consumption_power_w(self, action: DecodedAction, traffic_load: float) -> float:
        """Base Power + Dynamic Power adjusted by operation mode."""

        mode = action.operation_mode
        power_level = float(np.clip(action.power_level, 0.0, 1.0))
        load = float(np.clip(traffic_load, 0.0, 1.0))

        base_power = self.idle_power_w * self.MODE_BASE_MULTIPLIER[mode]
        dynamic_range = max(0.0, self.max_power_w - self.idle_power_w)
        dynamic_power = dynamic_range * power_level * (0.30 + 0.70 * load)
        cell_power = base_power + dynamic_power * self.MODE_DYNAMIC_MULTIPLIER[mode]
        return float(self.num_cells * min(cell_power, self.max_power_w))

    def solar_power_available_w(self, step: int) -> float:
        """Simple daytime solar curve used in V0/V1 energy context."""

        time_of_day = self.time_of_day(step)
        solar_curve = np.sin(np.pi * time_of_day)
        return float(max(0.0, solar_curve) * self.solar_power_max_w)

    def time_of_day(self, step: int) -> float:
        """Normalized time-of-day in [0, 1)."""

        seconds = (step * self.time_step_s) % 86_400.0
        return float(seconds / 86_400.0)

    def switching_penalty(
        self,
        action: DecodedAction,
        previous_action: DecodedAction | None,
    ) -> float:
        if previous_action is None:
            return 0.0

        power_weight = float(self._get_reward("power_switch_penalty", 1.0))
        mode_weight = float(self._get_reward("mode_switch_penalty", 1.0))
        power_delta = abs(action.power_level - previous_action.power_level)
        mode_changed = float(action.operation_mode != previous_action.operation_mode)
        return power_weight * power_delta + mode_weight * mode_changed

    def _get_scenario(self, name: str, default: Any) -> Any:
        if isinstance(self.scenario_config, dict):
            return self.scenario_config.get(name, default)
        return getattr(self.scenario_config, name, default)

    def _get_energy(self, name: str, default: Any) -> Any:
        if isinstance(self.energy_config, dict):
            return self.energy_config.get(name, default)
        return getattr(self.energy_config, name, default)

    def _get_reward(self, name: str, default: Any) -> Any:
        if self.reward_config is None:
            return default
        if isinstance(self.reward_config, dict):
            return self.reward_config.get(name, default)
        return getattr(self.reward_config, name, default)

