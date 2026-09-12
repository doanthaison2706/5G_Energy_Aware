"""Tests for the M10 readiness evaluation framework."""

from __future__ import annotations

import csv
import json

from simulation_ai.evaluation import evaluate_m10_readiness, write_m10_report


def test_m10_readiness_detects_tradeoff_and_reactive_baseline_value() -> None:
    report = evaluate_m10_readiness(seeds=(101, 102))

    assert len(report.policies) == 37
    assert report.power_qos_tradeoff_detected is True
    assert report.reactive_value_demonstrated is True
    assert report.operation_mode_dominance_detected is True
    assert report.official_ppo_evaluation_complete is False
    assert 0 <= report.best_fixed_action < 33


def test_m10_report_writes_json_and_csv(tmp_path) -> None:
    report = evaluate_m10_readiness(seeds=(101,))
    json_path, csv_path = write_m10_report(report, tmp_path)

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["scenario"] == "indoor_hotspot"
    assert payload["scenario_id"] == "indoor_hotspot"
    assert payload["telecom_core_version"] == "p0-delay-v1"
    assert payload["dependency_versions"]
    assert "source_revision" in payload
    assert isinstance(payload["source_dirty"], bool)
    assert payload["official_ppo_evaluation_complete"] is False

    with csv_path.open(newline="", encoding="utf-8") as report_file:
        rows = list(csv.DictReader(report_file))
    assert len(rows) == 37
    assert {row["policy_name"] for row in rows} >= {
        "performance",
        "balanced",
        "green",
        "rule_based",
        "fixed_action_0",
        "fixed_action_32",
    }
