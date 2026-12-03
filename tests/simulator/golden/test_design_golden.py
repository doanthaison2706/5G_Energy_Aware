from math import exp, fsum, hypot, log10, log2
from pathlib import Path

import numpy as np

from energy5g_sim import ConfigError, load
from energy5g_sim.engine.design import design_rate
from energy5g_sim.propagation import InHOfficeChannel

ROOT = Path(__file__).resolve().parents[3]
CFG = load(ROOT / "configs" / "scenarios" / "indoor_train.json")


def test_T_DES_01_vd10():
    cells = [(x, y) for x in range(10, 111, 20) for y in (15, 35)]
    noise = 10 ** ((-174 + 10 * log10(30_000) + 9) / 10)
    expected_efficiency = []
    for i in range(200):
        for j in range(50):
            x, y = (i + 0.5) * 120 / 200, j + 0.5
            powers = []
            for cx, cy in cells:
                d = hypot(x - cx, y - cy)
                probability = (
                    1 if d <= 5 else exp(-(d - 5) / 70.8) if d <= 49
                    else 0.54 * exp(-(d - 49) / 211.7)
                )
                distance_db = log10(hypot(d, 2))
                los = 32.4 + 17.3 * distance_db + 20 * log10(4)
                nlos = max(los, 38.3 * distance_db + 17.3 + 24.9 * log10(4))
                loss = los if probability >= 0.5 else nlos
                powers.append(10 ** ((23 - 10 * log10(3276) - loss) / 10))
            serving = max(powers)
            sinr = serving / (noise + 0.75 * (fsum(powers) - serving))
            assert sinr >= 0.1
            expected_efficiency.append(min(4.4, 0.6 * log2(1 + sinr)))

    exact_eta = len(expected_efficiency) / fsum(1 / eta for eta in expected_efficiency)
    exact_rate = 0.75 * 273 * 360_000 * exact_eta / 10
    eta_h, r_design_bps = design_rate(CFG)
    np.testing.assert_allclose((eta_h, r_design_bps), (exact_eta, exact_rate), rtol=1e-9, atol=0)
    np.testing.assert_allclose(exact_eta, 0.651155, atol=5e-7, rtol=0)
    np.testing.assert_allclose(exact_rate, 4_799_663, atol=0.5, rtol=0)
    mean_prb = fsum(r_design_bps / (eta * 360_000) for eta in expected_efficiency)
    mean_prb /= len(expected_efficiency)
    np.testing.assert_allclose(
        CFG.design_ue_per_trxp * mean_prb,
        CFG.design_peak_prb_ratio * CFG.n_rb,
        rtol=1e-9,
        atol=0,
    )


def test_T_CH_02_cache_includes_channel_class_identity():
    median = InHOfficeChannel(CFG)

    class ChannelA:
        calls = 0

        def median_loss_db(self, cell_pos_m, ue_pos_m):
            self.calls += 1
            return median.median_loss_db(cell_pos_m, ue_pos_m)

    class ChannelB:
        calls = 0

        def median_loss_db(self, cell_pos_m, ue_pos_m):
            self.calls += 1
            return median.median_loss_db(cell_pos_m, ue_pos_m) + 0.01

    channel_a = ChannelA()
    channel_b = ChannelB()
    result_a = design_rate(CFG, channel_a)
    result_b = design_rate(CFG, channel_b)
    assert result_a[0] != result_b[0]
    assert channel_a.calls == channel_b.calls == 1
    assert design_rate(CFG, ChannelA()) == result_a


def test_T_DES_01_rejects_zero_efficiency_design_point():
    class NoCoverageChannel:
        def median_loss_db(self, cell_pos_m, ue_pos_m):
            return np.full((ue_pos_m.shape[0], cell_pos_m.shape[0]), 300.0, dtype=np.float64)

    with np.testing.assert_raises(ConfigError):
        design_rate(CFG, NoCoverageChannel())
