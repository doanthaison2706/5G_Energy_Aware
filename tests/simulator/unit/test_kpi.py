from dataclasses import fields
from pathlib import Path

import numpy as np

from energy5g_sim import KpiRawEpisode, load
from energy5g_sim.engine.kpi import KpiAccumulator
from energy5g_sim.state import Mode

CFG = load(Path(__file__).resolve().parents[3] / "configs/scenarios/indoor_train.json")


def test_T_KPI_01_control_step_and_episode_use_raw_samples():
    episode = KpiAccumulator(2, CFG)
    first_control = KpiAccumulator(2, CFG)
    for value in range(25):
        for acc in (first_control, episode):
            acc.add_step([], [value, np.nan], [85, np.nan], [.95, 0],
                         [Mode.on, Mode.sleep], [14, 8], 5e-7, 1)
    second_control = KpiAccumulator(2, CFG)
    for acc in (second_control, episode):
        acc.add_step([{"ev": "drop", "kind": "b"},
                      {"ev": "handover", "ok": False, "forced": True}],
                     [500, 200], [90], [.75], [Mode.on], [14], 1e-7, 2, 1)
    assert first_control.result().n_cpu_over == first_control.result().n_prb_over == 25
    np.testing.assert_allclose(first_control.result().latency_p95_ms, 22.8, rtol=0, atol=1e-12)
    assert second_control.result().latency_mean_ms == 350
    kpi = episode.result(episode=True)
    assert isinstance(kpi, KpiRawEpisode)
    assert (kpi.drop_a, kpi.drop_b, kpi.drop_c, kpi.ho_fail) == (0, 1, 0, 1)
    assert kpi.n_clipped == 1
    assert kpi.n_connected_mean == 27 / 26
    assert kpi.cpu_max_pct == 90 and kpi.u_max_ratio == .95
    samples = np.array([*range(25), 500, 200], dtype=np.float64)
    np.testing.assert_allclose(kpi.energy_kwh, 25 * 5e-7 + 1e-7, atol=1e-12, rtol=0)
    np.testing.assert_allclose(kpi.latency_mean_ms, np.mean(samples), atol=1e-12, rtol=0)
    np.testing.assert_allclose(kpi.latency_p95_ms, np.percentile(samples, 95), atol=1e-12, rtol=0)
    copy = episode.latency_samples_ms()
    copy.fill(-1)
    np.testing.assert_array_equal(episode.latency_samples_ms(), samples)
    assert "drop_rate" not in {field.name for field in fields(kpi)}


def test_T_KPI_01_undefined_metrics_without_on_cells_or_samples():
    acc = KpiAccumulator(0, CFG)
    acc.add_step([], [], [np.nan], [0], [Mode.sleep], [8.6], 1e-7, 0)
    kpi = acc.result()
    assert kpi.n_connected_mean == 0
    assert np.isnan([kpi.latency_mean_ms, kpi.latency_p95_ms, kpi.cpu_max_pct, kpi.u_max_ratio]).all()
