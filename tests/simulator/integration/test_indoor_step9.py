"""Opt-in controlled comparison, with a resumable on-disk CSV."""

import csv
import fcntl
import json
import os
from collections import Counter
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import Core, load_pair
from energy5g_sim.engine.design import design_rate
from energy5g_sim.state import Mode

OUT = Path(__file__).parent / "_out" / "step9"
CONFIGS = {"C0": (-6, 0.75), "C1": (-8, 0.75), "C2": (-8, 0.60)}
LOADS = (0.5, 1.0)
SEEDS = (0, 1, 2)
KEY = ("file", "config", "policy", "load", "seed")
FIELDS = KEY + (
    "cfg_hash", "n_ue", "drop_a", "drop_b", "drop_c", "ue_with_drop", "ue_with_drop_pct",
    "drop_events_per_ue", "median_drop_per_dropped_ue", "latency_mean_ms", "latency_p95_ms",
    "energy_wh", "u_ratio_mean", "saturated_cells_mean", "connected_sinr_below_min_pct",
    "runtime_s", "elapsed_s",
)
METRICS = (
    "ue_with_drop_pct", "drop_events_per_ue", "latency_mean_ms", "latency_p95_ms", "energy_wh",
    "saturated_cells_mean",
)


def _configs(base, monkeypatch):
    configs = {}
    for label, load in product(CONFIGS, LOADS):
        sinr, prb = CONFIGS[label]
        pair = {
            role: replace(
                cfg, sinr_min_db=sinr, design_peak_prb_ratio=prb, load_profile_ratios=(load,),
                rlf_in_sync_offset_db=2, rlf_n310=1, rlf_n311=1,
            )
            for role, cfg in base.items()
        }
        contents = {f"indoor_{role}.json": json.dumps(asdict(cfg)) for role, cfg in pair.items()}
        with monkeypatch.context() as patch:
            patch.setattr(Path, "read_text", lambda path, **_: contents[path.name])
            validated = load_pair("indoor_train.json", "indoor_test1.json")
        assert validated == (pair["train"], pair["test1"])
        configs.update({(role, label, load): cfg for role, cfg in pair.items()})
    return configs


class MeasuredCore(Core):
    def __init__(self):
        super().__init__()
        self.drops_by_ue = Counter()
        self.steps = self.saturated = self.connected_samples = self.below_min = 0
        self.u_sum = 0.0

    def _physics(self, cfg, step, newly_sleeping):
        result = super()._physics(cfg, step, newly_sleeping)
        u = self._cell.u_ratio
        sinr = self._ue.sinr_db[self._ue.serving >= 0]
        assert np.isfinite(sinr).all() and np.all((0 <= u) & (u <= 1))
        self.steps += 1
        self.u_sum += float(u.mean())
        self.saturated += int(np.count_nonzero(u >= 0.99))
        self.connected_samples += sinr.size
        self.below_min += int(np.count_nonzero(sinr < cfg.sinr_min_db))
        drops = [event["ue"] for event in result[0] if event["ev"] == "drop"]
        assert len(drops) == len(set(drops))
        self.drops_by_ue.update(drops)
        return result


def _episode(cfg, seed, control):
    start = perf_counter()
    core = MeasuredCore()
    core.reset(cfg, seed)
    _, rate = design_rate(cfg)
    assert core._demand_bps == rate * cfg.traffic_scale * cfg.load_profile_ratios[0]
    controls = round(cfg.episode_length_s / cfg.control_step_s)
    for step in range(1, controls + 1):
        result = core.step(control)
        assert result.info["step_index"] == step and not result.terminated
        assert result.truncated == (step == controls)
        np.testing.assert_array_equal(result.obs.cell_mode == Mode.sleep, control.sleep)
    assert result.obs.sim_time_s == cfg.episode_length_s
    assert core.steps == round(cfg.episode_length_s / cfg.physics_step_s)
    kpi = core.get_kpi_raw_episode()
    drops = core.drops_by_ue
    events = kpi.drop_a + kpi.drop_b + kpi.drop_c
    assert sum(drops.values()) == events and kpi.drop_b == kpi.ho_fail
    assert np.isfinite(list(vars(kpi).values())).all() and core.connected_samples
    return {
        "cfg_hash": cfg.cfg_hash, "n_ue": kpi.n_ue,
        "drop_a": kpi.drop_a, "drop_b": kpi.drop_b, "drop_c": kpi.drop_c,
        "ue_with_drop": len(drops), "ue_with_drop_pct": 100 * len(drops) / kpi.n_ue,
        "drop_events_per_ue": events / kpi.n_ue,
        "median_drop_per_dropped_ue": median(drops.values()) if drops else "",
        "latency_mean_ms": kpi.latency_mean_ms, "latency_p95_ms": kpi.latency_p95_ms,
        "energy_wh": kpi.energy_kwh * 1000, "u_ratio_mean": core.u_sum / core.steps,
        "saturated_cells_mean": core.saturated / core.steps,
        "connected_sinr_below_min_pct": 100 * core.below_min / core.connected_samples,
        "runtime_s": perf_counter() - start,
    }


def _stats(name, values):
    return {f"{name}_mean": mean(values), f"{name}_min": min(values), f"{name}_max": max(values)}


def _write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def _summarize(rows, policies):
    groups, deltas = [], []
    for role, config, load in product(("train", "test1"), CONFIGS, LOADS):
        by_policy = {p: [rows[(role, config, p, load, seed)] for seed in SEEDS] for p in policies}
        baseline, sleep = by_policy["all_on"], by_policy["sleep_alt"]
        pairs = list(zip(baseline, sleep, strict=True))
        savings = [100 * (1 - float(alt["energy_wh"]) / float(on["energy_wh"])) for on, alt in pairs]
        for policy, records in by_policy.items():
            group = {"file": role, "config": config, "policy": policy, "load": load, "n_seeds": 3}
            for metric in METRICS:
                group.update(_stats(metric, [float(row[metric]) for row in records]))
            group.update(_stats("energy_saving_pct", savings if policy == "sleep_alt" else [0.] * 3))
            group["runtime_total_s"] = sum(float(row["runtime_s"]) for row in records)
            groups.append(group)
        if role == "train":
            delta = {"file": role, "config": config, "load": load, "n_seeds": 3}
            for metric, name in (("ue_with_drop_pct", "delta_ue_with_drop_pp"),
                                 ("latency_mean_ms", "delta_latency_mean_ms")):
                delta.update(_stats(name, [float(alt[metric]) - float(on[metric]) for on, alt in pairs]))
            deltas.append(delta)
    assert len(groups) == 24 and len(deltas) == 6
    _write(OUT / "groups.csv", groups)
    _write(OUT / "train_deltas.csv", deltas)


@pytest.mark.skipif(os.getenv("ENERGY5G_STEP9") != "1", reason="opt-in serial 72-episode comparison")
def test_indoor_step9_comparison(indoor_configs, all_on, sleep_alt, monkeypatch):
    configs = _configs(indoor_configs, monkeypatch)
    policies = {"all_on": all_on, "sleep_alt": sleep_alt}
    cases = list(product(("train", "test1"), CONFIGS, policies, LOADS, SEEDS))
    assert len(cases) == 72
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "episodes.csv").open("a+", newline="", encoding="utf-8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stream.seek(0)
        reader = csv.DictReader(stream)
        existing = list(reader)
        assert reader.fieldnames is None or tuple(reader.fieldnames) == FIELDS
        rows = {}
        for row in existing:
            key = (row["file"], row["config"], row["policy"], float(row["load"]), int(row["seed"]))
            assert key in cases and key not in rows
            assert row["cfg_hash"] == configs[(key[0], key[1], key[3])].cfg_hash
            rows[key] = row
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        if reader.fieldnames is None:
            writer.writeheader()

        start = perf_counter()
        elapsed_before = max((float(row["elapsed_s"]) for row in existing), default=0.0)
        print(f"STEP9 resuming from {len(rows)}/72", flush=True)
        for key in cases:
            role, label, policy, load, seed = key
            if not rows:
                first = True
            else:
                first = False
                projected = float(rows[cases[0]]["runtime_s"]) * len(cases)
                if projected > 40 * 60:
                    pytest.skip(f"first episode projects {projected / 60:.2f} min, above 40 min")
            if key in rows:
                continue
            cfg = configs[(role, label, load)]
            metrics = _episode(cfg, seed, policies[policy](cfg))
            row = dict(zip(KEY, key, strict=True))
            row.update(metrics, elapsed_s=elapsed_before + perf_counter() - start)
            writer.writerow(row)
            stream.flush()
            os.fsync(stream.fileno())
            rows[key] = row
            print(f"STEP9 {len(rows)}/72 {key} {metrics['runtime_s']:.2f}s", flush=True)
            if first:
                print(f"STEP9 first-episode projection {metrics['runtime_s'] * 72 / 60:.2f} min",
                      flush=True)

        assert len(rows) == 72
        _summarize(rows, policies)
