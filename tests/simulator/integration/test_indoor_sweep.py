"""Opt-in serial scenario sweep for SRS 7.3."""

import json
import os
from collections import Counter
from dataclasses import replace
from time import perf_counter

import numpy as np
import pytest

from energy5g_sim import Core
from energy5g_sim.engine.design import design_rate
from energy5g_sim.kernel.rng import make_streams
from energy5g_sim.state import Mode


def _print_record(name, **fields):
    print(name, json.dumps(fields, allow_nan=False), flush=True)


def _run_scenario(cfg, control, seed, load_ratio):
    start = perf_counter()
    core = Core()
    core.reset(cfg, seed)
    _, rate = design_rate(cfg)
    assert core._demand_bps == rate * cfg.traffic_scale * load_ratio
    drops = Counter()
    dropped_ues = set()
    mean_prb = np.zeros(control.sleep.size)
    power_wh = 0.
    steps = round(cfg.episode_length_s / cfg.control_step_s)
    for index in range(1, steps + 1):
        result = core.step(control)
        obs = result.obs
        assert result.info["step_index"] == index
        assert not result.terminated and result.truncated == (index == steps)
        on = obs.cell_mode == Mode.on
        assert np.array_equal(on, ~control.sleep)
        assert not result.info["clipped"].any()
        assert np.isfinite(obs.cell_tx_dbm).all() and np.isfinite(obs.cell_p_w).all()
        assert np.isfinite(obs.cell_cpu_pct[on]).all() and np.isnan(obs.cell_cpu_pct[~on]).all()
        assert np.all((obs.cell_u_ratio >= 0) & (obs.cell_u_ratio <= 1))
        assert np.all(obs.cell_u_ratio[~on] == 0) and np.all(obs.cell_n_ue[~on] == 0)
        assert obs.n_connected == obs.cell_n_ue.sum()
        assert bool(np.isfinite(obs.latency_mean_ms)) == bool(obs.n_connected)
        assert np.isfinite(obs.energy_kwh) and np.isfinite(obs.power_w)
        power_wh += obs.power_w * cfg.control_step_s / 3600
        mean_prb += obs.cell_u_ratio * cfg.n_rb
        seen = set()
        for event in result.events:
            if event["ev"] == "drop":
                pair = (event["step"], event["ue"])
                assert pair not in seen
                seen.add(pair)
                dropped_ues.add(event["ue"])
                drops[event["kind"]] += 1
    assert obs.sim_time_s == cfg.episode_length_s
    episode = core.get_kpi_raw_episode()
    assert (drops["a"], drops["b"], drops["c"]) == (
        episode.drop_a, episode.drop_b, episode.drop_c,
    )
    assert episode.drop_b == episode.ho_fail
    assert np.isfinite(list(vars(episode).values())).all()
    samples = core.get_episode_latency_samples()
    assert samples.size and np.isfinite(samples).all()
    energy_wh = episode.energy_kwh * 1000
    np.testing.assert_allclose(energy_wh, power_wh, rtol=1e-9, atol=0)
    return {
        "seed": seed, "ue": episode.n_ue,
        "a": episode.drop_a, "b": episode.drop_b, "c": episode.drop_c,
        "dropped_ue": len(dropped_ues), "latency_ms": episode.latency_mean_ms,
        "p95_ms": episode.latency_p95_ms, "energy_wh": energy_wh,
        "seconds": perf_counter() - start, "mean_prb": (mean_prb / steps).tolist(),
    }, samples


@pytest.mark.skipif(
    os.environ.get("ENERGY5G_SEED_SWEEP") != "1", reason="opt-in serial ten-seed scenario sweep"
)
@pytest.mark.parametrize("policies", [
    pytest.param(("all_on", "sleep_k"), id="baseline"),
    pytest.param(("sleep_alt",), id="alternating"),
])
def test_T_SCN_01_seed_sweep(indoor_configs, all_on, sleep_k, sleep_alt, policies):
    start = perf_counter()
    fixtures = {"all_on": all_on, "sleep_k": sleep_k, "sleep_alt": sleep_alt}
    for policy in policies:
        for role, cfg in indoor_configs.items():
            control = fixtures[policy](cfg)
            n_cell = control.sleep.size
            loads = {}
            for seed in range(10):
                rng = make_streams(seed, n_cell).load_level
                loads[seed] = cfg.load_profile_ratios[rng.integers(len(cfg.load_profile_ratios))]
            for load_ratio in sorted(set(loads.values())):
                records = []
                samples = []
                key = dict(role=role, policy=policy, load=load_ratio)
                for seed, chosen in loads.items():
                    if chosen == load_ratio:
                        try:
                            record, latency = _run_scenario(cfg, control, seed, load_ratio)
                        except Exception as error:
                            if hasattr(error, "add_note"):
                                error.add_note(f"{key}, seed={seed}")
                            raise
                        records.append(record)
                        samples.append(latency)
                        _print_record("EPISODE", **key, **record)
                pooled = np.concatenate(samples)
                totals = {tag: sum(r[tag] for r in records) for tag in ("a", "b", "c")}
                n_ue = sum(r["ue"] for r in records)
                _print_record(
                    "GROUP", **key, episodes=len(records), ue=n_ue, **totals,
                    drop_pct=100 * sum(totals.values()) / n_ue,
                    dropped_ue=sum(r["dropped_ue"] for r in records),
                    latency_ms=float(np.mean(pooled)), p95_ms=float(np.percentile(pooled, 95)),
                    energy_wh=float(np.mean([r["energy_wh"] for r in records])),
                )
    _print_record("SWEEPTIME", policies=policies, seconds=perf_counter() - start)


def test_T_SCN_01_peak_prb_and_alternating_layout(indoor_configs, sleep_alt):
    offered = {}
    for role, cfg in indoor_configs.items():
        eta_h, rate = design_rate(cfg)
        prb_bandwidth_hz = 12 * cfg.scs_khz * 1000
        offered[role] = (
            rate * cfg.n_ue_per_trxp * cfg.traffic_scale
            / (cfg.n_rb * prb_bandwidth_hz * eta_h)
            * np.asarray(cfg.load_profile_ratios)
        )
        sleep = sleep_alt(cfg).sleep.reshape(2, 6)
        np.testing.assert_array_equal(sleep.sum(axis=1), [3, 3])
        assert not (sleep[:, :-1] & sleep[:, 1:]).any()
        assert not (sleep[0] & sleep[1]).any()

    np.testing.assert_allclose(offered["train"], [.15, .375, .75], rtol=1e-9, atol=0)
    np.testing.assert_allclose(offered["test1"], [.1815, .45375, .9075], rtol=1e-9, atol=0)
    assert np.all(offered["test1"] > offered["train"])


@pytest.mark.skipif(
    os.environ.get("ENERGY5G_CONVERGENCE") != "1", reason="opt-in full-episode convergence run"
)
@pytest.mark.parametrize("policy", ["all_on", "sleep_alt"])
def test_T_CVG_01_episode_at_three_physics_steps(indoor_configs, all_on, sleep_alt, policy):
    base = indoor_configs["train"]
    seed = 5
    control = (all_on if policy == "all_on" else sleep_alt)(base)
    loads = base.load_profile_ratios
    rng = make_streams(seed, control.sleep.size).load_level
    load_ratio = loads[rng.integers(len(loads))]
    for dt in (0.04, 0.02, 0.01):
        cfg = replace(base, physics_step_s=dt)
        record, _ = _run_scenario(cfg, control, seed, load_ratio)
        _print_record(
            "CVG", role="train", policy=policy, load=load_ratio, dt=dt,
            ttt=round(cfg.ho_ttt_ms / (dt * 1000)), t310=round(cfg.rlf_timer_s / dt),
            wake=round(cfg.t_wake_s / dt), **record,
        )
