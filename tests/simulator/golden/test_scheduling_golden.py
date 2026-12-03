import numpy as np

from energy5g_sim.scheduling import schedule
from energy5g_sim.state import Mode


def _schedule_required_prb(needed_prb):
    needed = np.asarray(needed_prb, dtype=np.float64)
    return schedule(
        serving=np.zeros(needed.size, dtype=np.int32),
        mode=[Mode.on],
        demand_bps=needed * 360_000.0,
        eta=np.ones(needed.size, dtype=np.float64),
        backlog_bit=np.zeros(needed.size, dtype=np.float64),
        n_rb=273,
        scs_khz=30.0,
        physics_step_s=0.04,
        latency_base_ms=4.0,
        latency_cap_ms=500.0,
    )


def test_T_SCH_01_waterfilling_vd3():
    np.testing.assert_allclose(
        _schedule_required_prb([40.0, 100.0, 200.0]).prb_alloc,
        [40.0, 100.0, 133.0],
        rtol=1e-9,
        atol=0,
    )
    np.testing.assert_allclose(
        _schedule_required_prb([100.0, 100.0, 100.0]).prb_alloc,
        [91.0, 91.0, 91.0],
        rtol=1e-9,
        atol=0,
    )


def test_T_SCH_01_backlog_and_latency_vd4():
    first = schedule(
        serving=[0, 0, 0],
        mode=[Mode.on],
        demand_bps=[36e6, 36e6, 36e6],
        eta=[1.0, 1.0, 1.0],
        backlog_bit=[0.0, 0.0, 0.0],
        n_rb=273,
        scs_khz=30.0,
        physics_step_s=0.04,
        latency_base_ms=4.0,
        latency_cap_ms=500.0,
    )
    np.testing.assert_array_equal(first.prb_alloc, [91.0, 91.0, 91.0])
    np.testing.assert_allclose(first.backlog_bit, 129_600.0, rtol=1e-12)
    np.testing.assert_allclose(first.served_bps, 32_760_000.0, rtol=1e-12)
    assert first.u_ratio[0] == 1.0
    exact_first_latency = 4.0 + 1000.0 * 129_600.0 / 32_760_000.0
    np.testing.assert_allclose(first.latency_ms, exact_first_latency, rtol=1e-9, atol=0)
    np.testing.assert_allclose(exact_first_latency, 7.9560, atol=5e-5, rtol=0.0)

    second = schedule(
        serving=[0, 0, 0],
        mode=[Mode.on],
        demand_bps=[36e6, 36e6, 36e6],
        eta=[1.0, 1.0, 1.0],
        backlog_bit=first.backlog_bit,
        n_rb=273,
        scs_khz=30.0,
        physics_step_s=0.04,
        latency_base_ms=4.0,
        latency_cap_ms=500.0,
    )
    np.testing.assert_allclose(second.n_prb, 109.0, rtol=1e-12)
    np.testing.assert_array_equal(second.prb_alloc, [91.0, 91.0, 91.0])
    np.testing.assert_allclose(second.backlog_bit, 259_200.0, rtol=1e-12)
    exact_second_latency = 4.0 + 1000.0 * 259_200.0 / 32_760_000.0
    np.testing.assert_allclose(second.latency_ms, exact_second_latency, rtol=1e-9, atol=0)
    np.testing.assert_allclose(exact_second_latency, 11.9121, atol=5e-5, rtol=0.0)
