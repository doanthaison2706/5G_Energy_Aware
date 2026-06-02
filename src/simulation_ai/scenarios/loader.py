"""Utilities for loading scenario JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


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
    """Load a scenario JSON file into a dictionary."""

    scenario_path = resolve_scenario_path(name, scenario_dirs=scenario_dirs)
    try:
        with scenario_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ScenarioLoadError(f"Invalid scenario JSON: {scenario_path}") from exc

    if not isinstance(data, dict):
        raise ScenarioLoadError(f"Scenario JSON must contain an object: {scenario_path}")

    return data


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

