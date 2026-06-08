"""Summarize the exported synthetic traffic forecasting dataset.

Run from the repository root after exporting the dataset:
    python3 scripts/dataset_summary.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "traffic_dataset.csv"
SUMMARY_PATH = PROJECT_ROOT / "data" / "traffic_dataset_summary.csv"


def load_dataset(dataset_path: Path = DATASET_PATH) -> pd.DataFrame:
    """Load the traffic dataset CSV."""

    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {dataset_path}. "
            "Run scripts/export_traffic_dataset.py first."
        )
    return pd.read_csv(dataset_path)


def build_summary(dataset: pd.DataFrame) -> pd.DataFrame:
    """Build summary statistics for the forecasting dataset."""

    return dataset[["traffic_load", "ue_count"]].describe().reset_index(
        names="statistic"
    )


def save_summary(summary: pd.DataFrame, summary_path: Path = SUMMARY_PATH) -> None:
    """Save summary statistics to CSV."""

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(summary_path, index=False)


def main() -> None:
    """Print dataset details and write a summary CSV."""

    dataset = load_dataset()
    summary = build_summary(dataset)
    save_summary(summary)

    print(f"row_count={len(dataset)}")
    print(f"column_names={list(dataset.columns)}")
    print("traffic_load_statistics")
    print(dataset["traffic_load"].describe().to_string())
    print("ue_count_statistics")
    print(dataset["ue_count"].describe().to_string())
    print(f"saved_to={SUMMARY_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
