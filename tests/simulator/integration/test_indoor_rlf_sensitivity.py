"""Opt-in serial sensitivity measurements, with no scenario files changed."""

import json
import os
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import ConfigError, Core, load_pair
from energy5g_sim.engine.design import design_rate
from energy5g_sim.link import sinr_matrix, spectral_eff
from energy5g_sim.scheduling import schedule
from energy5g_sim.state import Mode

SEED = 5
pytestmark = pytest.mark.skipif(
    os.environ.get("ENERGY5G_RLF_SENSITIVITY") != "1", reason="opt-in serial RLF sensitivity sweep"
)


def _validated_pair(configs, monkeypatch, **changes):
    candidates = {
        f"indoor_{role}.json": replace(base, load_profile_ratios=(1.0,), **changes)
        for role, base in configs.items()
    }
    payloads = {name: json.dumps(asdict(cfg), allow_nan=False) for name, cfg in candidates.items()}
    # Exercise the original loader and pair checks against in-memory file contents.
    def read_text(path, **kwargs):
        return payloads[path.name]

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_text", read_text)
        pair = load_pair("indoor_train.json", "indoor_test1.json")
    assert tuple(candidates.values()) == pair
    return pair


def _print_record(kind, **fields):
    print(kind, json.dumps(fields, allow_nan=False), flush=True)


def test_all_on_rlf_probe_t0(indoor_configs, monkeypatch):
    for cfg in _validated_pair(indoor_configs, monkeypatch):
        core = Core()
        core.reset(cfg, SEED)
        ue, cell = core._ue, core._cell
        connected = ue.serving >= 0
        serving = ue.serving[connected]
        n_cells = len(cell.mode)
        assert np.all(cell.mode == Mode.on) and np.all(cell.u_prev_ratio == 0)
        counts = np.bincount(serving, minlength=n_cells)
        for prev in (.75, 0., 1.):
            matrix = sinr_matrix(ue.rsrp_dbm, np.full(n_cells, prev), cfg.scs_khz, cfg.nf_db)
            sinr = matrix[np.flatnonzero(connected), serving]
            bins = np.bincount(np.searchsorted([-6, -4, 0], sinr, side="right"), minlength=4)
            assert np.isfinite(sinr).all() and bins.sum() == len(serving)
            _print_record(
                "SINR", role=cfg.role, u_prev=prev, connected=len(serving),
                counts=bins.tolist(), pct=(100 * bins / len(serving)).tolist(),
            )
            if prev != .75:
                continue
            eta = np.zeros(len(connected))
            eta[connected] = spectral_eff(
                sinr, cfg.se_alpha, cfg.se_snr_min_db, cfg.se_max_bps_hz,
            )
            assert (eta[connected] > 0).all()
            allocation = schedule(
                ue.serving, cell.mode, ue.demand_bps, eta, ue.backlog_bit, cfg.n_rb,
                cfg.scs_khz, cfg.physics_step_s, cfg.latency_base_ms, cfg.latency_cap_ms,
            )
            requested = np.bincount(serving, weights=allocation.n_prb[connected], minlength=n_cells)
            order = np.argsort(-requested, kind="stable")
            _print_record(
                "CELL", role=cfg.role, ue_count_by_cell=counts.tolist(),
                ue_count_min_median_max=[int(counts.min()), float(np.median(counts)), int(counts.max())],
                cells_above_10=int((counts > 10).sum()), cells_above_14=int((counts > 14).sum()),
                prb_request_desc=[[int(i), float(requested[i])] for i in order],
                cells_above_273_prb=int((requested > cfg.n_rb).sum()),
            )


class SensitivityCore(Core):
    def __init__(self):
        super().__init__()
        self.drop_count_by_ue = Counter()
        self.physics_steps = 0
        self.u_total = 0.
        self.saturated_total = 0
        self.connected_samples = 0
        self.low_sinr_samples = 0

    def _physics(self, cfg, step, newly_sleeping):
        result = super()._physics(cfg, step, newly_sleeping)
        utilization = self._cell.u_ratio
        sinr = self._ue.sinr_db[self._ue.serving >= 0]
        assert np.all((0 <= utilization) & (utilization <= 1)) and np.isfinite(sinr).all()
        self.physics_steps += 1
        self.u_total += float(utilization.mean())
        self.saturated_total += int((utilization >= .99).sum())
        self.connected_samples += sinr.size
        self.low_sinr_samples += int((sinr < -6).sum())
        drops = [event["ue"] for event in result[0] if event["ev"] == "drop"]
        assert len(drops) == len(set(drops))
        self.drop_count_by_ue.update(drops)
        return result


def _run(cfg, all_on):
    start = perf_counter()
    control = all_on(cfg)
    core = SensitivityCore()
    core.reset(cfg, SEED)
    eta_h, rate = design_rate(cfg)
    assert cfg.load_profile_ratios == (1.,)
    assert core._demand_bps == rate * cfg.traffic_scale
    steps = round(cfg.episode_length_s / cfg.control_step_s)
    for index in range(1, steps + 1):
        result = core.step(control)
        assert result.info["step_index"] == index and not result.terminated
        assert result.truncated == (index == steps)
        assert (result.obs.cell_mode == Mode.on).all()
    assert result.obs.sim_time_s == cfg.episode_length_s
    assert core.physics_steps == round(cfg.episode_length_s / cfg.physics_step_s)
    kpi = core.get_kpi_raw_episode()
    counts = core.drop_count_by_ue
    drops = (kpi.drop_a, kpi.drop_b, kpi.drop_c)
    assert sum(counts.values()) == sum(drops) and kpi.drop_b == kpi.ho_fail
    assert np.isfinite(list(vars(kpi).values())).all()
    return {
        "drop": drops, "ue_with_drop": len(counts), "ue": kpi.n_ue,
        "ue_with_drop_pct": 100 * len(counts) / kpi.n_ue,
        "median_drop_per_dropped_ue": float(np.median(list(counts.values()))) if counts else None,
        "mean_latency_ms": kpi.latency_mean_ms, "p95_ms": kpi.latency_p95_ms,
        "mean_u_ratio": core.u_total / core.physics_steps,
        "mean_saturated_cells": core.saturated_total / core.physics_steps,
        "connected_sinr_lt_minus6_pct": 100 * core.low_sinr_samples / core.connected_samples,
        "eta_h": eta_h, "r_design_bps": rate, "seconds": perf_counter() - start,
    }


@pytest.mark.parametrize(("experiment", "changes"), [
    pytest.param("S1", {"rlf_in_sync_offset_db": 0}, id="S1-offset-0"),
    pytest.param("S1", {"rlf_in_sync_offset_db": 4}, id="S1-offset-4"),
    pytest.param("S2", {"rlf_n310": 3, "rlf_n311": 3}, id="S2-n310-n311-3"),
    pytest.param("S2", {"rlf_n310": 5, "rlf_n311": 5}, id="S2-n310-n311-5"),
    pytest.param("S3", {"sinr_min_db": -8}, id="S3-sinr-min-minus8"),
    pytest.param("S3", {"sinr_min_db": -10}, id="S3-sinr-min-minus10"),
    pytest.param("S4", {"design_peak_prb_ratio": .6}, id="S4-design-ratio-06"),
])
def test_all_on_rlf_sensitivity(indoor_configs, all_on, monkeypatch, experiment, changes):
    try:
        pair = _validated_pair(indoor_configs, monkeypatch, **changes)
    except ConfigError as err:
        _print_record("LOADER_REJECTED", experiment=experiment, changes=changes, reason=str(err))
        pytest.skip(f"loader rejected configuration: {err}")
    for cfg in pair:
        record = _run(cfg, all_on)
        _print_record("RLF", role=cfg.role, experiment=experiment, changes=changes, **record)
