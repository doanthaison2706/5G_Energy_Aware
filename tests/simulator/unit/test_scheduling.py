import numpy as np

from energy5g_sim.scheduling import schedule
from energy5g_sim.state import Mode


def test_T_SCH_01_zero_efficiency_has_zero_rate_and_capped_latency():
    result = schedule(
        [0], [Mode.on], [36e6], [0.0], [0.0], 273, 30.0, 0.04, 4.0, 500.0
    )
    assert result.n_prb[0] == 0.0
    assert result.prb_alloc[0] == 0.0
    assert result.served_bps[0] == 0.0
    assert result.backlog_bit[0] == 1_440_000.0
    assert result.latency_ms[0] == 500.0


def test_T_BKL_01_backlog_survives_handover_and_clears_when_unconnected():
    result = schedule(
        serving=[1, -1],
        mode=[Mode.sleep, Mode.on],
        demand_bps=[0.0, 0.0],
        eta=[1.0, 1.0],
        backlog_bit=[1_000_000.0, 55.0],
        n_rb=1,
        scs_khz=30.0,
        physics_step_s=0.04,
        latency_base_ms=4.0,
        latency_cap_ms=500.0,
    )
    assert result.backlog_bit[0] == 985_600.0
    assert result.backlog_bit[1] == 0.0
    assert np.isnan(result.latency_ms[1])


def test_T_SCH_01_fair_allocation_is_order_independent_and_bounded():
    needed_prb = np.array([20.0, 80.0, 150.0, 200.0], dtype=np.float64)
    demand_bps = needed_prb * 360_000.0
    inputs = dict(
        mode=[Mode.on],
        demand_bps=demand_bps,
        eta=np.ones(4, dtype=np.float64),
        backlog_bit=np.zeros(4, dtype=np.float64),
        n_rb=273,
        scs_khz=30.0,
        physics_step_s=0.04,
        latency_base_ms=4.0,
        latency_cap_ms=500.0,
    )
    actual = schedule(serving=np.zeros(4, dtype=np.int32), **inputs)
    order = np.array([3, 1, 0, 2])
    shuffled = schedule(
        serving=np.zeros(4, dtype=np.int32),
        mode=inputs["mode"],
        demand_bps=demand_bps[order],
        eta=inputs["eta"][order],
        backlog_bit=inputs["backlog_bit"][order],
        n_rb=inputs["n_rb"],
        scs_khz=inputs["scs_khz"],
        physics_step_s=inputs["physics_step_s"],
        latency_base_ms=inputs["latency_base_ms"],
        latency_cap_ms=inputs["latency_cap_ms"],
    )
    np.testing.assert_allclose(actual.prb_alloc, shuffled.prb_alloc[np.argsort(order)], rtol=1e-12)
    assert np.all(actual.prb_alloc <= actual.n_prb)
    np.testing.assert_allclose(actual.prb_alloc[2:], actual.prb_alloc[2])
    assert actual.prb_alloc.sum() <= 273.0 + 1e-9
