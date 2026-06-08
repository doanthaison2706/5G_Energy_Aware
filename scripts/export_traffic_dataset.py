"""Export synthetic traffic data for the forecasting mini-project.

Run from the repository root:
    python3 scripts/export_traffic_dataset.py
"""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.config import DEFAULT_CONFIG
from simulation_ai.scenarios import load_scenario
from simulation_ai.traffic import TrafficGenerator, TrafficSeries

EPISODES = 100
STEPS_PER_EPISODE = 300
TARGET_HORIZONS = (1, 5, 10)
OUTPUT_PATH = PROJECT_ROOT / "data" / "traffic_dataset.csv"


def default_scenario_config() -> dict[str, Any]:
    """Return the default scenario configuration for traffic generation."""

    scenario_name = getattr(DEFAULT_CONFIG, "scenario", "indoor_hotspot")
    return load_scenario(scenario_name)


def episode_to_rows(episode_id: int, series: TrafficSeries) -> list[dict[str, object]]:
    """Convert one generated traffic episode into CSV-ready row dictionaries."""

    if series.episode_steps < STEPS_PER_EPISODE:
        raise ValueError(
            f"Traffic episode has {series.episode_steps} steps; "
            f"expected at least {STEPS_PER_EPISODE}"
        )

    denominator = max(STEPS_PER_EPISODE - 1, 1)
    rows: list[dict[str, object]] = []
    for step in range(STEPS_PER_EPISODE):
        snapshot = series.get_step(step)
        rows.append(
            {
                "episode_id": episode_id,
                "step": step,
                "traffic_load": snapshot.traffic_load,
                "ue_count": snapshot.ue_count,
                "traffic_demand_bps": snapshot.traffic_demand_bps,
                "mobility_event": snapshot.mobility_event,
                "time_ratio": step / denominator,
            }
        )
    return rows


def build_dataset(num_episodes: int = EPISODES) -> pd.DataFrame:
    """Generate all episodes and add per-episode forecasting targets."""

    scenario_config = default_scenario_config()
    generator = TrafficGenerator(
        scenario_config=scenario_config,
        network_config=DEFAULT_CONFIG.network,
        seed=42,
    )

    rows: list[dict[str, object]] = []
    for episode_id in range(num_episodes):
        series = generator.generate_episode(seed=42 + episode_id)
        rows.extend(episode_to_rows(episode_id, series))

    dataset = pd.DataFrame(rows)
    grouped_load = dataset.groupby("episode_id")["traffic_load"]
    for horizon in TARGET_HORIZONS:
        dataset[f"traffic_load_t_plus_{horizon}"] = grouped_load.shift(-horizon)

    return dataset.dropna(
        subset=[f"traffic_load_t_plus_{horizon}" for horizon in TARGET_HORIZONS]
    ).reset_index(drop=True)


def export_dataset(output_path: Path = OUTPUT_PATH) -> pd.DataFrame:
    """Generate and save the forecasting traffic dataset."""

    dataset = build_dataset()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(output_path, index=False)
    return dataset


def main() -> None:
    """Write the dataset CSV and print a compact export summary."""

    dataset = export_dataset()
    saved_to = OUTPUT_PATH.relative_to(PROJECT_ROOT)
    print(f"dataset_rows={len(dataset)}")
    print(f"num_episodes={dataset['episode_id'].nunique()}")
    print(f"saved_to={saved_to}")


if __name__ == "__main__":
    main()
