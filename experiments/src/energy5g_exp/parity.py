"""Exact per-seed comparison against the archived step15 and step17 results."""

import csv
import struct
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

from .manifest import canonical_load
from .storage import read_run

FLOAT_METRICS = ("latency_mean_ms", "latency_p95_ms", "power_mean_w", "energy_kwh")
STEP15_METRICS = (
    "n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop",
    *FLOAT_METRICS, "n_cpu_over", "n_prb_over", "latency_samples",
    "latency_cap_samples", "eta_zero_samples",
)
STEP17_METRICS = (
    "n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "latency_samples",
    "latency_mean_ms", "latency_p95_ms",
)

MetricKey = tuple[str, str, str, int, str]
MetricValue = bool | int | float


class Reference(NamedTuple):
    line: int
    key: MetricKey
    value: MetricValue


class ParityError(ValueError):
    pass


def compare_metrics(
    actual: Mapping[MetricKey, MetricValue], reference: Iterable[Reference], source: Path
) -> int:
    seen = set()
    for line, key, expected in reference:
        prefix = f"{source}:{line}: load/policy/direction/seed/metric={key}"
        if key in seen:
            raise ParityError(f"{prefix}: duplicate reference")
        if key not in actual:
            raise ParityError(f"{prefix}: missing actual value")
        value = actual[key]
        if type(value) is float and type(expected) is float:
            match = struct.pack(">d", value) == struct.pack(">d", expected)
        else:
            match = type(value) is type(expected) and value == expected
        if not match:
            raise ParityError(f"{prefix}: expected {expected!r}, got {value!r}")
        seen.add(key)
    if missing := actual.keys() - seen:
        raise ParityError(f"{source}: missing reference for {min(missing)}")
    return len(seen)


def _references(
    path: Path, cases: set[tuple[str, str, str, int]], *, step17: bool
) -> Iterable[Reference]:
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if not row["seed"].isdigit():
                continue
            case = (canonical_load(float(row["load"])), row["policy"], row["direction"],
                    int(row["seed"]))
            if case not in cases:
                continue
            if step17:
                metric = row["metric"]
                if metric not in STEP17_METRICS:
                    continue
                if row["match"] != "True":
                    raise ParityError(f"{path}:{reader.line_num}: archived gate failed for "
                                      f"{(*case, metric)}")
                values = ((metric, row["actual"]),)
            else:
                values = ((metric, row[metric]) for metric in STEP15_METRICS)
            for metric, value in values:
                cast = float if metric in FLOAT_METRICS else int
                yield Reference(reader.line_num, (*case, metric), cast(value))


def compare_archives(run_dirs: Iterable[Path], archive: Path) -> dict[Path, int]:
    cases = {}
    for run_dir in run_dirs:
        _, table, _ = read_run(run_dir)
        row, = table.to_pylist()
        case = (canonical_load(row["load_ratio"]), row["policy"], row["interference"], row["seed"])
        if case in cases:
            raise ParityError(f"{run_dir}: duplicate episode for {case}")
        cases[case] = row
    if not cases:
        raise ParityError("provide at least one completed episode")
    counts = {}
    for relative, metrics, step17 in (
        ("step15/seeds.csv", STEP15_METRICS, False),
        ("step17/baseline_check.csv", STEP17_METRICS, True),
    ):
        path = archive / relative
        actual = {(*case, metric): row[metric]
                  for case, row in cases.items() for metric in metrics}
        counts[path] = compare_metrics(actual, _references(path, set(cases), step17=step17), path)
    return counts
