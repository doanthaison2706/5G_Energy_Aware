import json
import math
from pathlib import Path

import numpy as np
import pytest

from energy5g_exp import scheduler, storage
from energy5g_exp.manifest import run_id, source_tree_sha256
from energy5g_exp.parity import ParityError, Reference, compare_metrics
from energy5g_exp.query import query_run

pytestmark = pytest.mark.unit


@pytest.fixture
def identity():
    return {
        "cfg_hash": "cfg",
        "core_version": "0.2.0",
        "git_commit": None,
        "git_dirty": None,
        "source_tree_sha256": "src",
        "scenario_sha256": "scenario",
        "seed": 0,
        "policy": "all_on",
        "policy_params": {},
        "interference": "B",
        "load_ratio": "0.5",
        "experiment_params": {"scheduler": "default", "options": {"a": 1, "b": True}},
        "started_at_utc": "2026-12-02T00:00:00+00:00",
    }


def test_run_id_ignores_key_order_and_timestamps(identity):
    reordered = dict(reversed(tuple(identity.items())))
    reordered.update(started_at_utc="later", completed_at_utc="later still", load_ratio="0.500")
    reordered["experiment_params"] = {"options": {"b": True, "a": 1}, "scheduler": "default"}
    assert run_id(identity) == run_id(reordered)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("seed", 1),
        ("load_ratio", "1"),
        ("git_commit", "123"),
        ("git_dirty", True),
        ("source_tree_sha256", "changed"),
        ("scenario_sha256", "changed"),
    ],
)
def test_run_id_changes_with_inputs(identity, name, value):
    assert run_id(identity) != run_id({**identity, name: value})


def test_source_hash_only_tracks_simulator_src(tmp_path):
    src = tmp_path / "simulator" / "src"
    src.mkdir(parents=True)
    file = src / "module.py"
    file.write_text("x = 1\n", encoding="utf-8")
    before = source_tree_sha256(src)
    (tmp_path / "unrelated.txt").write_text("new file", encoding="utf-8")
    (src / "module.pyc").write_bytes(b"cache")
    assert source_tree_sha256(src) == before
    file.write_text("x = 2\n", encoding="utf-8")
    assert source_tree_sha256(src) != before


def test_comparator_reports_first_differing_reference_row():
    good = ("0.5", "all_on", "B", 0, "drop_a")
    first = ("0.5", "all_on", "B", 0, "energy_kwh")
    later = ("0.5", "all_on", "B", 1, "drop_a")
    actual = {good: 0, first: math.nextafter(1.0, 2.0), later: 3}
    refs = [Reference(2, good, 0), Reference(4, first, 1.0), Reference(5, later, 4)]
    with pytest.raises(ParityError) as error:
        compare_metrics(actual, refs, Path("reference.csv"))
    assert str(error.value) == (
        f"reference.csv:4: load/policy/direction/seed/metric={first}: "
        "expected 1.0, got 1.0000000000000002"
    )


@pytest.mark.parametrize(("left", "right"), [(True, 1), (-0.0, 0.0)])
def test_comparator_keeps_flags_and_float64_bits_exact(left, right):
    key = ("1", "all_on", "B", 1, "metric")
    with pytest.raises(ParityError, match="expected"):
        compare_metrics({key: left}, [Reference(2, key, right)], Path("reference.csv"))


def test_reader_does_not_open_parquet_before_manifest_complete(tmp_path, monkeypatch):
    (tmp_path / "manifest.json").write_text(json.dumps({"status": "running"}), encoding="utf-8")

    def fail(*args, **kwargs):
        pytest.fail("tried to access Parquet")

    monkeypatch.setattr(storage.pq, "ParquetFile", fail)
    monkeypatch.setattr(storage.pq, "read_table", fail)
    with pytest.raises(ValueError, match="manifest status is not complete"):
        storage.read_run(tmp_path)
    with pytest.raises(ValueError, match="manifest status is not complete"):
        query_run(tmp_path, "SELECT count(*) FROM episodes")


def test_publish_only_exposes_complete_run(tmp_path):
    run = tmp_path / "example-run"
    manifest = {"run_id": run.name, "schema_version": 1, "trace_profile": "full"}
    episode = dict.fromkeys(storage.EPISODES.names, 0)
    episode.update(
        run_id=run.name, schema_version=1, cfg_hash="cfg", policy="all_on", interference="B"
    )
    event = {
        "run_id": run.name, "schema_version": 1, "step": 15000, "ordinal": 0,
        "t_s": 600.0, "kind": "episode_end", "ue_id": None, "cell_id": None, "payload_json": "{}",
    }
    with pytest.raises(ValueError, match="invalid event primary key"):
        storage.publish_run(run, manifest, episode, [event, event])
    assert not run.exists()
    storage.publish_run(run, manifest, episode, [event])
    published, episodes, events = storage.read_run(run)
    assert published["status"] == "complete"
    assert episodes.to_pylist() == [episode]
    assert events.to_pylist() == [event]
    assert query_run(
        run,
        "SELECT seed, step FROM episodes JOIN events USING (run_id) WHERE kind = ?",
        ("episode_end",),
    ) == [(0, 15000)]
    assert list(tmp_path.iterdir()) == [run]
    with pytest.raises(FileExistsError):
        storage.publish_run(run, manifest, episode, [])
    assert storage.read_run(run)[2].to_pylist() == [event]


def test_scheduler_counts_without_mutating_inputs_or_replacing_result(monkeypatch):
    cap = 500.0
    args = (
        np.array([0, 0, 0, -1]), np.array([2]), np.array([10.0, 10.0, 1e8, 0.0]),
        np.array([0.0, 2.0, 2.0, 0.0]), np.zeros(4), 10, 30.0, 0.04, 0.0, cap,
    )
    expected = scheduler.schedule(*args)
    original = [arg.copy() for arg in args[:5]]

    def delegate(*forwarded):
        assert all(sent is received for sent, received in zip(args, forwarded, strict=True))
        return expected

    monkeypatch.setattr(scheduler, "schedule", delegate)
    counting = scheduler.CountingScheduler()
    assert counting.schedule(*args) is expected
    assert counting.physics_steps == 1
    assert counting.latency_samples == 3
    assert counting.latency_cap_samples == 2
    assert counting.eta_zero_samples == 1
    for current, snapshot in zip(args[:5], original, strict=True):
        np.testing.assert_array_equal(current, snapshot)
