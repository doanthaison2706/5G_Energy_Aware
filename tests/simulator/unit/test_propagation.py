from math import erf, exp, log10, sqrt
from pathlib import Path

import numpy as np

from energy5g_sim import load
from energy5g_sim.kernel.rng import make_streams
from energy5g_sim.propagation import InHOfficeChannel, normal_cdf, p_los, path_loss, place_cells

ROOT = Path(__file__).resolve().parents[3]
CFG = load(ROOT / "configs" / "scenarios" / "indoor_train.json")


def test_T_CH_01_path_loss_vd1_values_and_rounded_golden():
    los, nlos = path_loss(np.array([10.0]), 4.0)
    exact_los = 32.4 + 17.3 * log10(10.0) + 20.0 * log10(4.0)
    exact_nlos = max(exact_los, 38.3 * log10(10.0) + 17.30 + 24.9 * log10(4.0))
    np.testing.assert_allclose([los[0], nlos[0]], [exact_los, exact_nlos], atol=1e-3, rtol=0)
    np.testing.assert_allclose([exact_los, exact_nlos], [61.74, 70.59], atol=0.005, rtol=0)

    probability = p_los(np.array([5.0, 10.0, 49.0, 100.0, sqrt(10400)]))
    exact = [1, exp(-5 / 70.8), exp(-44 / 70.8), 0.54 * exp(-51 / 211.7),
             0.54 * exp(-(sqrt(10400) - 49) / 211.7)]
    np.testing.assert_allclose(probability, exact, atol=1e-6, rtol=0)
    np.testing.assert_allclose(exact[2:], [0.537155, 0.424394, 0.420442], atol=5e-7, rtol=0)


def test_T_CH_01_normal_cdf_matches_erf_approximation():
    values = np.array([-3.0, -1.0, 0.0, 1.0, 3.0], dtype=np.float64)
    expected = np.array([0.5 * (1.0 + erf(value / sqrt(2.0))) for value in values])
    np.testing.assert_allclose(normal_cdf(values), expected, atol=1.5e-7, rtol=0.0)


def test_T_CH_01_channel_loss_and_median_loss_contract():
    cell_pos = place_cells(CFG)
    assert cell_pos.shape == (12, 3)
    assert cell_pos.dtype == np.float64
    np.testing.assert_array_equal(cell_pos[0], [10.0, 15.0, 3.0])
    np.testing.assert_array_equal(cell_pos[-1], [110.0, 35.0, 3.0])

    ue_pos = np.array([[10.0, 15.0, 1.0], [20.0, 15.0, 1.0]], dtype=np.float64)
    channel = InHOfficeChannel(CFG)
    median = channel.median_loss_db(cell_pos, ue_pos)
    assert median.shape == (2, 12)
    exact = 32.4 + 17.3 * log10(2) + 20 * log10(4)
    np.testing.assert_allclose(median[0, 0], exact, atol=1e-3, rtol=0)
    np.testing.assert_allclose(exact, 49.6490, atol=5e-5, rtol=0)

    streams = make_streams(17, 12)
    rngs = {
        name: getattr(streams, name)
        for name in ("field_los", "field_sf_los", "field_sf_nlos")
    }
    channel.reset(CFG, rngs)
    loss_first, los_first = channel.loss_db(cell_pos, ue_pos)
    loss_second, los_second = channel.loss_db(cell_pos, ue_pos)
    assert loss_first.shape == los_first.shape == (2, 12)
    assert loss_first.dtype == np.float64
    assert los_first.dtype == np.bool_
    assert np.isfinite(loss_first).all()
    np.testing.assert_array_equal(loss_first, loss_second)
    np.testing.assert_array_equal(los_first, los_second)
