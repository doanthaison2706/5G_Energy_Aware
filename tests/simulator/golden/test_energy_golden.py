from dataclasses import replace
from pathlib import Path

import numpy as np

from energy5g_sim import Core, CoreControl, load
from energy5g_sim.energy import apply_control, cpu, init_cells, power, tick_wake
from energy5g_sim.state import Mode

CFG = load(Path(__file__).resolve().parents[3] / "configs/scenarios/indoor_train.json")


def test_T_PWR_01_vd5_cpu():
    result = cpu(
        np.array([0, .75, .75, .15, .375, 1, 1]),
        np.array([0, 10, 20, 10, 5, 99, 99], dtype=np.int32),
        np.array([Mode.on] * 5 + [Mode.sleep, Mode.waking], dtype=np.int8),
        CFG,
    )
    np.testing.assert_allclose(result[:5], [10, 60, 85, 40, 35], rtol=1e-9, atol=0)
    assert np.isnan(result[5:]).all()


def test_T_PWR_02_vd5_power_and_energy():
    exact_23 = 13.6 + 4 * 10 ** ((23 - 30) / 10)
    exact_3 = 13.6 + 4 * 10 ** ((3 - 30) / 10)
    exact = [exact_23, exact_3, 8.6]
    actual = power(np.array([Mode.on, Mode.waking, Mode.sleep]), np.array([23., 3., 23.]), CFG)
    np.testing.assert_allclose(actual, exact, rtol=1e-9, atol=0)
    np.testing.assert_allclose(exact[:2], [14.3981, 13.6080], rtol=0, atol=5e-5)

    core = Core()
    core.reset(CFG, 7)
    for sleeping, printed, exact_power in (
        (0, 172.7773, 12 * exact_23),
        (8, 126.3924, 8 * 8.6 + 4 * exact_23),
        (12, 103.2, 12 * 8.6),
    ):
        control = CoreControl(np.arange(12) < sleeping, np.full(12, 23.))
        result = core.step(control)
        np.testing.assert_allclose(result.obs.power_w, exact_power, rtol=1e-9, atol=0)
        np.testing.assert_allclose(result.kpi.energy_kwh, exact_power / 3_600_000, rtol=1e-9, atol=0)
        assert abs(printed - exact_power) <= (0.05 if sleeping == 12 else 5e-5)
    exact_wh = 12 * exact_23 * 600 / 3600
    assert abs(exact_wh - 28.7962) <= 5e-5
    assert abs(exact_wh / 1000 - 0.0287962) <= 5e-8
    assert abs(12 * exact_23 / 3_600 - 0.0479937) <= 5e-8
    core.reset(replace(CFG, control_step_s=CFG.physics_step_s), 7)
    first = core.step(CoreControl(np.zeros(12, dtype=bool), np.full(12, 23.)))
    exact_physics_kwh = 12 * exact_23 * .04 / 3_600_000
    np.testing.assert_allclose(first.obs.energy_kwh, exact_physics_kwh, rtol=1e-9, atol=0)
    assert abs(exact_physics_kwh - 1.91975e-6) <= 5e-12


def test_T_PWR_02_mode_table_and_tx_clipping():
    cell = init_cells(CFG)
    cell.mode[:6] = [Mode.on, Mode.on, Mode.waking, Mode.waking, Mode.sleep, Mode.sleep]
    cell.wake_left_step[2:4] = 10
    control = CoreControl(np.arange(12) % 2 == 0, np.tile([0., 25.], 6))
    newly, events = apply_control(control, cell, CFG, 1)
    np.testing.assert_array_equal(
        cell.mode[:6], [Mode.sleep, Mode.on, Mode.sleep, Mode.waking, Mode.sleep, Mode.waking]
    )
    np.testing.assert_array_equal(cell.wake_left_step[:6], [0, 0, 0, 10, 0, 25])
    np.testing.assert_array_equal(newly[:6], [True, False, True, False, False, False])
    np.testing.assert_array_equal(cell.tx_dbm, np.tile([3., 23.], 6))
    assert sum(event["ev"] == "clip" for event in events) == 12
    cell.mode.fill(Mode.sleep)
    instant = CoreControl(np.zeros(12, dtype=bool), np.full(12, 23.))
    apply_control(instant, cell, replace(CFG, t_wake_s=0.), 2)
    assert np.all(cell.mode == Mode.on) and not np.any(cell.wake_left_step)


def test_T_PWR_02_vd9_waking_draws_power_until_25th_tick():
    exact = 13.6 + 4 * 10 ** (-.7)
    cell = init_cells(CFG)
    cell.mode[0] = Mode.sleep
    apply_control(CoreControl(np.zeros(12, dtype=bool), np.full(12, 23.)), cell, CFG, 1)
    for step in range(1, 26):
        assert cell.mode[0] == Mode.waking
        assert cell.wake_left_step[0] == 26 - step
        np.testing.assert_allclose(power(cell.mode, cell.tx_dbm, CFG)[0], exact, rtol=1e-9, atol=0)
        events = tick_wake(cell, CFG, step)
    assert cell.mode[0] == Mode.on
    assert events == [{"step": 25, "t_s": 1., "ev": "cell_mode", "cell": 0,
                       "from": "waking", "to": "on"}]
