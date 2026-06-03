"""Checks for V0 scenario normalization.

Run from the repository root:
    python3 scripts/test_scenario_loader_v0.py
"""

from __future__ import annotations

from math import isclose
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from simulation_ai.scenarios import load_scenario


def assert_close(actual: float, expected: float) -> None:
    assert isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9), (
        f"expected {expected}, got {actual}"
    )


def main() -> None:
    scenario = load_scenario("indoor_hotspot")

    assert scenario["scenario_id"] == "indoor_hotspot"
    assert scenario["num_sites"] == 12
    assert scenario["num_sectors"] == 1
    assert scenario["num_cells"] == 12
    assert scenario["episode_steps"] == 300
    assert scenario["length_m"] > 0.0
    assert scenario["width_m"] > 0.0

    assert_close(scenario["carrier_frequency_hz"], 4e9)
    assert_close(scenario["carrier_frequency_ghz"], 4.0)
    assert_close(scenario["system_bandwidth_hz"], 200e6)
    assert_close(scenario["ue_speed_mps"], 3.0 / 3.6)
    assert_close(scenario["drop_call_threshold"], 0.01)
    assert_close(scenario["latency_threshold_ms"], 50.0)
    assert_close(scenario["cpu_usage_threshold"], 0.90)
    assert_close(scenario["prb_usage_threshold"], 0.90)
    assert_close(scenario["min_tx_power_dbm"], 10.0)
    assert_close(scenario["max_tx_power_dbm"], 23.0)
    assert_close(scenario["idle_power_w"], 15.0)
    assert_close(scenario["max_power_w"], 50.0)

    print("scenario_loader_v0=pass")


if __name__ == "__main__":
    main()
