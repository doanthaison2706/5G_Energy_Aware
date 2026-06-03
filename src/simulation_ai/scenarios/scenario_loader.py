"""Utilities for loading scenario JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np


PACKAGE_SCENARIOS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ROOT_SCENARIOS_DIR = PROJECT_ROOT / "scenarios"
DEFAULT_SCENARIO_DIRS = (PACKAGE_SCENARIOS_DIR, ROOT_SCENARIOS_DIR)


class ScenarioLoadError(RuntimeError):
    """Raised when a scenario file exists but cannot be parsed."""


def _normalize_scenario_name(name: str | Path) -> Path:
    path = Path(name)
    if path.suffix:
        return path
    return path.with_suffix(".json")


def resolve_scenario_path(
    name: str | Path,
    scenario_dirs: tuple[Path, ...] = DEFAULT_SCENARIO_DIRS,
) -> Path:
    """Resolve a scenario JSON path by name or explicit path.

    Search order:
    1. Explicit absolute or relative path, if it exists.
    2. JSON files next to this loader: src/simulation_ai/scenarios.
    3. Root-level scenarios directory: scenarios.
    """

    scenario_path = _normalize_scenario_name(name)
    if scenario_path.exists():
        return scenario_path.resolve()

    for scenario_dir in scenario_dirs:
        candidate = scenario_dir / scenario_path
        if candidate.exists():
            return candidate.resolve()

    searched = ", ".join(str(path) for path in scenario_dirs)
    raise FileNotFoundError(
        f"Scenario '{name}' not found. Searched current path and: {searched}"
    )


def load_scenario(
    name: str | Path,
    scenario_dirs: tuple[Path, ...] = DEFAULT_SCENARIO_DIRS,
) -> dict[str, Any]:
    """Load and normalize a scenario JSON file.

    Scenario JSON is the single source for deployment, radio, traffic, power,
    and QoS threshold parameters. The returned dict uses snake_case names and
    normalized units so simulator modules do not need to guess JSON units.
    """

    scenario_path = resolve_scenario_path(name, scenario_dirs=scenario_dirs)
    try:
        with scenario_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ScenarioLoadError(f"Invalid scenario JSON: {scenario_path}") from exc

    if not isinstance(data, dict):
        raise ScenarioLoadError(f"Scenario JSON must contain an object: {scenario_path}")

    return normalize_scenario(data)


def normalize_scenario(data: dict[str, Any]) -> dict[str, Any]:
    """Normalize scenario keys and units into the simulator contract."""

    normalized = dict(data)

    num_sites = int(_get(data, "num_sites", "numSites", default=12))
    num_sectors = int(_get(data, "num_sectors", "numSectors", default=1))
    num_cells = num_sites * num_sectors
    sim_time_s = float(_get(data, "sim_time_s", "simTime", default=300.0))
    time_step_s = float(_get(data, "time_step_s", "timeStep", default=1.0))
    isd_m = float(_get(data, "inter_site_distance_m", "isd", default=20.0))
    length_m, width_m = _layout_size_m(data, num_cells=num_cells, isd_m=isd_m)

    carrier_frequency_hz = float(
        _get(data, "carrier_frequency_hz", "carrierFrequency", default=4e9)
    )
    system_bandwidth_hz = float(
        _get(data, "system_bandwidth_hz", "systemBandwidth", default=200e6)
    )

    normalized.update(
        {
            "name": str(_get(data, "name", default="Unnamed Scenario")),
            "description": str(_get(data, "description", default="")),
            "scenario_id": str(
                _get(
                    data,
                    "scenario_id",
                    "deploymentScenario",
                    "scenario",
                    default="indoor_hotspot",
                )
            ),
            "carrier_frequency_hz": carrier_frequency_hz,
            "carrier_frequency_ghz": carrier_frequency_hz / 1e9,
            "system_bandwidth_hz": system_bandwidth_hz,
            "layout": str(_get(data, "layout", default="single_layer_indoor")),
            "inter_site_distance_m": isd_m,
            "num_sites": num_sites,
            "num_sectors": num_sectors,
            "num_cells": num_cells,
            "antenna_height_m": float(
                _get(data, "antenna_height_m", "antennaHeight", default=3.0)
            ),
            "cell_radius_m": float(
                _get(data, "cell_radius_m", "cellRadius", default=15.0)
            ),
            "length_m": length_m,
            "width_m": width_m,
            "num_ues": int(_get(data, "num_ues", "numUEs", default=120)),
            "user_distribution": str(
                _get(data, "user_distribution", "userDistribution", default="100%_indoor")
            ),
            "ue_speed_mps": _speed_mps(
                _get(data, "ue_speed_mps", "ueSpeed", default=3.0)
            ),
            "indoor_ratio": float(_get(data, "indoor_ratio", "indoorRatio", default=1.0)),
            "outdoor_speed_mps": _speed_mps(
                _get(data, "outdoor_speed_mps", "outdoorSpeed", default=3.0)
            ),
            "min_tx_power_dbm": float(
                _get(data, "min_tx_power_dbm", "minTxPower", default=10.0)
            ),
            "max_tx_power_dbm": float(
                _get(data, "max_tx_power_dbm", "maxTxPower", default=23.0)
            ),
            "max_power_w": float(_get(data, "max_power_w", "basePower", default=50.0)),
            "idle_power_w": float(_get(data, "idle_power_w", "idlePower", default=15.0)),
            "sim_time_s": sim_time_s,
            "time_step_s": time_step_s,
            "episode_steps": int(sim_time_s / time_step_s),
            "rsrp_serving_threshold_dbm": float(
                _get(
                    data,
                    "rsrp_serving_threshold_dbm",
                    "rsrpServingThreshold",
                    default=-110.0,
                )
            ),
            "rsrp_target_threshold_dbm": float(
                _get(
                    data,
                    "rsrp_target_threshold_dbm",
                    "rsrpTargetThreshold",
                    default=-100.0,
                )
            ),
            "rsrp_measurement_threshold_dbm": float(
                _get(
                    data,
                    "rsrp_measurement_threshold_dbm",
                    "rsrpMeasurementThreshold",
                    default=-115.0,
                )
            ),
            "drop_call_threshold": _ratio(
                _get(data, "drop_call_threshold", "dropCallThreshold", default=1.0)
            ),
            "latency_threshold_ms": float(
                _get(data, "latency_threshold_ms", "latencyThreshold", default=50.0)
            ),
            "cpu_usage_threshold": _ratio(
                _get(data, "cpu_usage_threshold", "cpuThreshold", default=90.0)
            ),
            "prb_usage_threshold": _ratio(
                _get(data, "prb_usage_threshold", "prbThreshold", default=90.0)
            ),
            "traffic_lambda": float(
                _get(data, "traffic_lambda", "trafficLambda", default=20.0)
            ),
            "peak_hour_multiplier": float(
                _get(data, "peak_hour_multiplier", "peakHourMultiplier", default=1.5)
            ),
        }
    )
    normalized["solar_power_max_w"] = float(
        _get(data, "solar_power_max_w", default=normalized["num_cells"] * normalized["max_power_w"])
    )
    normalized["grid_price_per_kwh"] = float(_get(data, "grid_price_per_kwh", default=0.0))
    normalized["carbon_intensity_kg_per_kwh"] = float(
        _get(data, "carbon_intensity_kg_per_kwh", default=0.0)
    )
    normalized["traffic_demand_per_ue_bps"] = float(
        _get(data, "traffic_demand_per_ue_bps", "trafficDemandPerUE", default=5e6)
    )
    return normalized


def _get(data: dict[str, Any], *names: str, default: Any) -> Any:
    for name in names:
        if name in data:
            return data[name]
    return default


def _ratio(value: Any) -> float:
    number = float(value)
    if number >= 1.0:
        return number / 100.0
    return number


def _speed_mps(value: Any) -> float:
    speed = float(value)
    if speed > 1.5:
        return speed / 3.6
    return speed


def _layout_size_m(
    data: dict[str, Any],
    *,
    num_cells: int,
    isd_m: float,
) -> tuple[float, float]:
    length = _get(data, "length_m", "L", default=None)
    width = _get(data, "width_m", "W", default=None)
    if length is not None and width is not None:
        return float(length), float(width)

    aspect_ratio = float(_get(data, "layout_aspect_ratio", default=2.4))
    columns = int(np.ceil(np.sqrt(num_cells * aspect_ratio)))
    rows = int(np.ceil(num_cells / columns))
    return float((columns + 1) * isd_m), float((rows + 1) * isd_m)


def list_scenarios(
    scenario_dirs: tuple[Path, ...] = DEFAULT_SCENARIO_DIRS,
) -> list[str]:
    """List available scenario names without the .json suffix."""

    names: set[str] = set()
    for scenario_dir in scenario_dirs:
        if not scenario_dir.exists():
            continue
        for path in scenario_dir.glob("*.json"):
            names.add(path.stem)
    return sorted(names)
