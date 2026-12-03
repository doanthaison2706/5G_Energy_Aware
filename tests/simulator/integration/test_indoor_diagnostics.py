"""Opt-in, read-only episode diagnostics for Indoor all_on."""

import csv
import json
import os
from collections import Counter
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import Core
from energy5g_sim.engine.design import design_rate
from energy5g_sim.kernel.rng import make_streams
from energy5g_sim.link import sinr_matrix, spectral_eff
from energy5g_sim.scheduling import schedule
from energy5g_sim.state import Mode

QUANTILES = (5, 25, 50, 75, 95)
WINDOW_S = 30


def _eta(cfg, sinr):
    return spectral_eff(sinr, cfg.se_alpha, cfg.se_snr_min_db, cfg.se_max_bps_hz)


def _percentiles(values, suffix):
    return {
        f"p{q}_{suffix}": float(value)
        for q, value in zip(QUANTILES, np.percentile(values, QUANTILES))
    }


def _write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


class DiagnosticCore(Core):
    def observe_physics(self, cfg, key, *, capture_geometry):
        n_ue = len(self._ue.serving)
        n_cell = len(self._cell.mode)
        self.key = key
        self.window_steps = round(WINDOW_S / cfg.physics_step_s)
        self.sinr = np.empty((self.window_steps, n_ue))
        self.backlog = np.empty_like(self.sinr)
        self.zero_rate = np.empty(self.sinr.shape, dtype=bool)
        self.utilization = np.empty((self.window_steps, n_cell))
        self.prb = np.empty_like(self.utilization)
        self.nearest = (
            np.empty((round(cfg.episode_length_s / cfg.physics_step_s), n_ue))
            if capture_geometry else None
        )
        self.drop_counts = Counter()
        self.drop_counts_window = Counter()
        self.drop_rows = []
        self.windows = []
        self.ue_backlog = []

    def _physics(self, cfg, step, newly_sleeping):
        result = super()._physics(cfg, step, newly_sleeping)
        ue, cell = self._ue, self._cell
        connected = ue.serving >= 0
        slot = (step - 1) % self.window_steps
        self.sinr[slot] = ue.sinr_db
        self.backlog[slot] = ue.backlog_bit
        self.zero_rate[slot] = ue.served_bps == 0
        self.utilization[slot] = cell.u_ratio
        self.prb[slot] = np.bincount(
            ue.serving[connected], weights=ue.prb_alloc[connected], minlength=len(cell.mode)
        )
        if self.nearest is not None:
            xy = ue.pos_m[:, None, :2] - cell.pos_m[None, :, :2]
            self.nearest[step - 1] = np.hypot(xy[..., 0], xy[..., 1]).min(axis=1)

        drops = [event for event in result[0] if event["ev"] == "drop"]
        assert len({event["ue"] for event in drops}) == len(drops)
        self.drop_counts.update(event["kind"] for event in drops)
        self.drop_counts_window.update(event["kind"] for event in drops)
        if drops and self.nearest is not None:
            # Same positions/channel fields as the original radio calculation, without a random draw.
            _, los = self._channel.loss_db(cell.pos_m, ue.pos_m)
            pre_drop_sinr = sinr_matrix(
                ue.rsrp_dbm, cell.u_prev_ratio, cfg.scs_khz, cfg.nf_db
            )
            for event in drops:
                user, serving = event["ue"], event["cell"]
                assert event["step"] == step and serving >= 0
                self.drop_rows.append({
                    **self.key, "physics_step": step, "time_s": event["t_s"],
                    "ue": user, "drop_kind": event["kind"], "old_serving": serving,
                    "nearest_cell_2d_m": float(self.nearest[step - 1, user]),
                    "old_serving_los": "LOS" if los[user, serving] else "NLOS",
                    "old_serving_sinr_db": float(pre_drop_sinr[user, serving]),
                })
        if slot == self.window_steps - 1:
            self._close_window(cfg, step)
        return result

    def _close_window(self, cfg, step):
        n_ue = len(self._ue.serving)
        end = step * cfg.physics_step_s
        connected = ~np.isnan(self.sinr)
        samples = self.sinr[connected]
        assert samples.size and np.isfinite(samples).all()
        assert np.isfinite(self.backlog).all() and np.all(self.backlog >= 0)
        assert np.all((0 <= self.utilization) & (self.utilization <= 1))
        np.testing.assert_allclose(self.prb, self.utilization * cfg.n_rb, rtol=0, atol=1e-9)
        mean_u = self.utilization.mean(axis=0)
        mean_prb = self.prb.mean(axis=0)
        self.windows.append({
            **self.key, "window_start_s": end - WINDOW_S, "window_end_s": end,
            "none_end": int((self._ue.serving < 0).sum()),
            "t310_end": int((self._ue.t310_step >= 0).sum()),
            **{f"cumulative_{kind}": self.drop_counts[kind] for kind in "abc"},
            **{f"new_{kind}": self.drop_counts_window[kind] for kind in "abc"},
            "new_drop_events_per_100_ue": 100 * sum(self.drop_counts_window.values()) / n_ue,
            "u_ratio_mean_all_cells": float(mean_u.mean()),
            "prb_mean_all_cells": float(mean_prb.mean()),
            "cells_with_window_mean_u_ge_099": int((mean_u >= 0.99).sum()),
            "saturated_cells_mean_per_step": float((self.utilization >= 0.99).sum(axis=1).mean()),
            **{f"mean_u_cell_{i:02}": float(u) for i, u in enumerate(mean_u)},
            **{f"mean_prb_cell_{i:02}": float(prb) for i, prb in enumerate(mean_prb)},
            **_percentiles(samples, "sinr_db"),
            **_percentiles(_eta(cfg, samples), "eta_bps_hz"),
            "connected_samples": int(samples.size),
            "connected_sinr_lt_minus6_pct": float(100 * (samples < -6).mean()),
            "backlog_mean_bits_per_ue": float(self.backlog.mean()),
            "x_zero_end_all": int(self.zero_rate[-1].sum()),
            "x_zero_end_connected": int((self.zero_rate[-1] & connected[-1]).sum()),
            "x_zero_mean_all": float(self.zero_rate.sum(axis=1).mean()),
            "x_zero_mean_connected": float((self.zero_rate & connected).sum(axis=1).mean()),
        })
        self.ue_backlog.extend({
            **self.key, "window_end_s": end, "ue": i, "mean_backlog_bits": float(bits),
        } for i, bits in enumerate(self.backlog.mean(axis=0)))
        self.drop_counts_window.clear()


def _design_probe(core, cfg, rate):
    ue, cell = core._ue, core._cell
    connected = ue.serving >= 0
    n_cell = len(cell.mode)
    assert (cell.mode == Mode.on).all() and (cell.u_prev_ratio == 0).all()
    assert not ue.backlog_bit.any()
    rows = []
    for u_prev in (0.75, 0., 1.):
        matrix = sinr_matrix(ue.rsrp_dbm, np.full(n_cell, u_prev), cfg.scs_khz, cfg.nf_db)
        serving_sinr = matrix[np.flatnonzero(connected), ue.serving[connected]]
        eta = np.zeros(len(connected))
        eta[connected] = _eta(cfg, serving_sinr)
        allocation = schedule(
            ue.serving, cell.mode, np.where(connected, rate * cfg.traffic_scale, 0),
            eta, ue.backlog_bit, cfg.n_rb, cfg.scs_khz, cfg.physics_step_s,
            cfg.latency_base_ms, cfg.latency_cap_ms,
        )
        rows.append({
            "u_prev": u_prev, "allocated_u_ratio_mean": float(allocation.u_ratio.mean()),
            "allocated_prb_per_cell_mean": float(allocation.prb_alloc.sum() / n_cell),
            "requested_prb_per_cell_mean_eta_positive": float(allocation.n_prb.sum() / n_cell),
            "cells_with_u_ge_099": int((allocation.u_ratio >= 0.99).sum()),
            "connected_ues": int(connected.sum()),
            "serving_sinr_lt_minus6_pct": float(100 * (serving_sinr < -6).mean()),
            "connected_eta_zero": int((eta[connected] == 0).sum()),
            **{f"u_cell_{i:02}": float(u) for i, u in enumerate(allocation.u_ratio)},
        })
    assert (cell.u_prev_ratio == 0).all() and not ue.backlog_bit.any()
    return rows


def _geometry_summary(core):
    drops = core.drop_rows
    counts = Counter(event["ue"] for event in drops)
    steps = np.unique([event["physics_step"] - 1 for event in drops])
    return {
        "first_drop": drops[0], "dropped_ues": len(counts),
        "drop_count_histogram": dict(sorted(Counter(counts.values()).items())),
        "per_ue_drop_min_median_max": np.percentile(list(counts.values()), [0, 50, 100]).tolist(),
        "serving_los_nlos": dict(Counter(row["old_serving_los"] for row in drops)),
        "drop_sinr_ge_minus6": sum(row["old_serving_sinr_db"] >= -6 for row in drops),
        "samples_drop": len(drops), "samples_all": int(core.nearest.size),
        "samples_all_at_drop_steps": int(core.nearest[steps].size),
        "distance_drop_m": _percentiles([row["nearest_cell_2d_m"] for row in drops], "m"),
        "distance_all_m": _percentiles(core.nearest, "m"),
        "distance_all_at_drop_steps_m": _percentiles(core.nearest[steps], "m"),
    }


@pytest.mark.skipif(
    os.environ.get("ENERGY5G_DIAGNOSTICS") != "1", reason="opt-in four-episode Indoor diagnosis"
)
def test_all_on_indoor_diagnostics(indoor_configs, all_on, tmp_path):
    start = perf_counter()
    windows, ue_backlog = [], []
    for role, seed, load in [("train", 2, .2), ("train", 7, .5), ("train", 5, 1.), ("test1", 5, 1.)]:
        started = perf_counter()
        cfg = indoor_configs[role]
        control = all_on(cfg)
        key = {"role": role, "seed": seed, "load": load}
        loads = cfg.load_profile_ratios
        rng = make_streams(seed, len(control.sleep)).load_level
        assert loads[rng.integers(len(loads))] == load
        core = DiagnosticCore()
        core.reset(cfg, seed)
        eta_h, rate = design_rate(cfg)
        assert core._demand_bps == rate * cfg.traffic_scale * load
        geometry = role == "train" and seed == 5
        if geometry:
            probe = _design_probe(core, cfg, rate)
            _write_csv(tmp_path / "design_probe.csv", probe)
            print("DESIGN", json.dumps({"eta_h": eta_h, "rate_bps": rate, "probes": probe}), flush=True)
        core.observe_physics(cfg, key, capture_geometry=geometry)
        for index in range(1, 601):
            result = core.step(control)
            assert result.info["step_index"] == index and not result.terminated
            assert result.truncated == (index == 600)
        assert result.obs.sim_time_s == 600 and len(core.windows) == 20
        kpi = core.get_kpi_raw_episode()
        assert tuple(core.drop_counts[k] for k in "abc") == (kpi.drop_a, kpi.drop_b, kpi.drop_c)
        assert kpi.drop_b == kpi.ho_fail and np.isfinite(list(vars(kpi).values())).all()
        if geometry:
            assert len(core.drop_rows) == sum(core.drop_counts.values())
            _write_csv(tmp_path / "drop_events_train_seed5.csv", core.drop_rows)
            print("GEOMETRY", json.dumps(_geometry_summary(core)), flush=True)
        windows.extend(core.windows)
        ue_backlog.extend(core.ue_backlog)
        print("EPISODE", json.dumps({
            **key, "drop": [kpi.drop_a, kpi.drop_b, kpi.drop_c],
            "latency_ms": kpi.latency_mean_ms, "p95_ms": kpi.latency_p95_ms,
            "energy_wh": kpi.energy_kwh * 1000, "seconds": perf_counter() - started,
        }), flush=True)
    assert len(windows) == 80
    _write_csv(tmp_path / "windows_30s.csv", windows)
    _write_csv(tmp_path / "ue_backlog_30s.csv", ue_backlog)
    print(f"REPORT {tmp_path} elapsed={perf_counter() - start:.3f}s", flush=True)
