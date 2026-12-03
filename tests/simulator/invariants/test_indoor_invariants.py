from dataclasses import replace

import numpy as np
import pytest
from numpy.random import PCG64, Generator, SeedSequence

from energy5g_sim import Core, CoreControl
from energy5g_sim.energy import apply_control, cpu, init_cells, power, tick_wake
from energy5g_sim.link import rsrp_from_loss, sinr_matrix, spectral_eff
from energy5g_sim.propagation import path_loss
from energy5g_sim.scheduling import schedule
from energy5g_sim.state import Mode

SAMPLES = 20


@pytest.fixture
def rng():
    return Generator(PCG64(SeedSequence(53)))


def _schedule(needed, *, serving=None, mode=None):
    return schedule(
        np.zeros(len(needed), dtype=np.int32) if serving is None else serving,
        [Mode.on] if mode is None else mode,
        needed * 360_000, np.ones(len(needed)), np.zeros(len(needed)),
        273, 30., .04, 4., 500.,
    )


def test_T_INV_01_distance_and_tx_rsrp_monotonicity(rng):
    for _ in range(SAMPLES):
        near = rng.uniform(2, 90, (4, 3))
        far = near + rng.uniform(1, 30, near.shape)
        tx = rng.uniform(3, 20, 3)
        mode = [Mode.on] * 3
        near_loss, _ = path_loss(near, 4)
        far_loss, _ = path_loss(far, 4)
        rsrp = rsrp_from_loss(tx, mode, 273, near_loss)
        assert np.all(rsrp_from_loss(tx, mode, 273, far_loss) <= rsrp)
        assert np.all(rsrp_from_loss(tx + 1, mode, 273, near_loss) >= rsrp)


def test_T_INV_02_interference_lowers_sinr_and_spectral_efficiency(rng):
    for _ in range(SAMPLES):
        rsrp = rng.uniform(-115, -65, (4, 3))
        low_use = rng.uniform(0, .5, 3)
        high_use = low_use + rng.uniform(0, .5, 3)
        better = sinr_matrix(rsrp, low_use, 30, 9)
        worse = sinr_matrix(rsrp, high_use, 30, 9)
        assert np.all(worse <= better)
        assert np.all(spectral_eff(worse, .6, -10, 4.4) <= spectral_eff(better, .6, -10, 4.4))


def test_T_INV_03_more_load_cannot_lower_latency_and_prb_is_bounded(rng):
    for _ in range(SAMPLES):
        needs = rng.uniform(1, 150, 6)
        low = _schedule(needs)
        high = _schedule(needs * rng.uniform(1.1, 2))
        assert np.all(high.latency_ms >= low.latency_ms - 1e-9)
        assert np.sum(low.prb_alloc) <= 273 + 1e-9
        assert np.sum(high.prb_alloc) <= 273 + 1e-9


def test_T_INV_04_max_min_grants_do_not_exceed_need_and_share_shortage_equally(rng):
    for _ in range(SAMPLES):
        needs = rng.uniform(1, 200, 7)
        result = _schedule(needs)
        assert np.all(result.prb_alloc <= result.n_prb + 1e-9)
        shortage = result.prb_alloc < result.n_prb - 1e-9
        if np.any(shortage):
            split = result.prb_alloc[shortage]
            np.testing.assert_allclose(split, split[0], rtol=0, atol=1e-9)


def test_T_INV_05_more_tx_or_traffic_cannot_lower_energy(indoor_configs, rng):
    cfg = indoor_configs["train"]
    cfg = replace(cfg, control_step_s=cfg.physics_step_s, n_ue_per_trxp=1)
    core = Core()
    for index in range(SAMPLES):
        tx = rng.uniform(3, 20, 12)
        sleep = rng.integers(0, 2, 12).astype(bool)
        core.reset(cfg, index)
        baseline = core.step(CoreControl(sleep, tx)).obs.energy_kwh
        core.reset(cfg, index)
        higher_tx = core.step(CoreControl(sleep, tx + 1)).obs.energy_kwh
        core.reset(replace(cfg, traffic_scale=cfg.traffic_scale * 2), index)
        higher_traffic = core.step(CoreControl(sleep, tx)).obs.energy_kwh
        assert higher_tx >= baseline
        assert higher_traffic >= baseline


def test_T_INV_06_sleep_removes_interference_service_and_cpu_prb(indoor_configs, rng):
    cfg = indoor_configs["train"]
    mode = np.array([Mode.sleep, Mode.on], dtype=np.int8)
    for _ in range(SAMPLES):
        tx = rng.uniform(3, 23, 2)
        path = rng.uniform(50, 90, (2, 2))
        rsrp = rsrp_from_loss(tx, mode, 273, path)
        assert np.isnan(rsrp[:, 0]).all()
        np.testing.assert_array_equal(
            sinr_matrix(rsrp, [1, .4], 30, 9), sinr_matrix(rsrp, [0, .4], 30, 9)
        )
        allocation = _schedule(rng.uniform(1, 300, 2), serving=[0, 1], mode=mode)
        assert allocation.u_ratio[0] == allocation.served_bps[0] == 0
        assert np.isnan(allocation.latency_ms[0])
        assert np.isnan(cpu(allocation.u_ratio, np.array([0, 1], dtype=np.int32), mode, cfg)[0])
        np.testing.assert_allclose(power(mode, tx, cfg)[0], 8.6, rtol=1e-9, atol=0)


def test_T_INV_07_waking_cannot_serve_until_countdown_finishes(indoor_configs, rng):
    cfg = indoor_configs["train"]
    for _ in range(SAMPLES):
        cell = init_cells(cfg)
        c = rng.integers(0, 12)
        cell.mode[c] = Mode.sleep
        control = CoreControl(np.zeros(12, dtype=bool), rng.uniform(3, 23, 12))
        apply_control(control, cell, cfg, 1)
        for elapsed in range(rng.integers(0, 25)):
            tick_wake(cell, cfg, elapsed + 1)
        remaining = int(cell.wake_left_step[c])
        assert 1 <= remaining <= 25
        demand = rng.uniform(1, 200, 1)
        assert _schedule(demand, serving=[c], mode=cell.mode).served_bps[0] == 0
        for _ in range(remaining):
            tick_wake(cell, cfg, 25 - cell.wake_left_step[c] + 1)
        assert cell.mode[c] == Mode.on
        assert _schedule(demand, serving=[c], mode=cell.mode).served_bps[0] > 0


def test_T_INV_08_drop_is_counted_once_and_ues_move_at_bounded_speed(indoor_configs, rng):
    cfg = indoor_configs["train"]
    cfg = replace(cfg, control_step_s=cfg.physics_step_s, n_ue_per_trxp=1)
    limit = cfg.ue_group_speed_kmh[0] / 3.6 * cfg.physics_step_s
    core = Core()
    for seed in rng.integers(0, 10_000, SAMPLES):
        initial = core.reset(cfg, seed)
        before = core.get_render_state()["ue_pos_m"]
        control = CoreControl(np.ones(12, dtype=bool), rng.uniform(3, 23, 12))
        result = core.step(control)
        drops = [event["ue"] for event in result.events if event["ev"] == "drop"]
        assert len(set(drops)) == len(drops) == initial.n_connected == result.kpi.drop_c
        after = core.get_render_state()["ue_pos_m"]
        assert np.all(np.linalg.norm(after - before, axis=1) <= limit + 1e-9)
        assert core.step(control).kpi.drop_c == 0
        assert core.get_kpi_raw_episode().drop_c == len(drops)


def test_T_INV_09_energy_is_sum_of_instantaneous_power(indoor_configs, rng):
    cfg = indoor_configs["train"]
    cfg = replace(cfg, control_step_s=cfg.physics_step_s)
    core = Core()
    core.reset(cfg, 7)
    total = 0.
    for _ in range(SAMPLES):
        control = CoreControl(rng.integers(0, 2, 12).astype(bool), rng.uniform(3, 23, 12))
        result = core.step(control)
        exact_power = sum(
            8.6 if mode == Mode.sleep else 13.6 + 4 * 10 ** ((tx - 30) / 10)
            for mode, tx in zip(result.obs.cell_mode, control.tx_dbm)
        )
        exact_step_kwh = exact_power * cfg.physics_step_s / 3_600_000
        total += exact_step_kwh
        np.testing.assert_allclose(result.kpi.energy_kwh, exact_step_kwh, rtol=1e-9, atol=0)
        np.testing.assert_allclose(result.obs.energy_kwh, total, rtol=1e-9, atol=0)
