from math import log10, log2, sqrt

import numpy as np

from energy5g_sim.link import rsrp_from_loss, sinr_matrix, spectral_eff
from energy5g_sim.state import Mode


def test_T_CH_01_rsrp_vd1():
    loss_db = [32.4 + 17.3 * log10(d) + 20 * log10(4) for d in (2, sqrt(104), 102)]
    loss_db.append(38.3 * log10(102) + 17.3 + 24.9 * log10(4))
    actual = rsrp_from_loss([23.0], [Mode.on], 273, np.array(loss_db)[:, None])[:, 0]
    exact = 23 - 10 * log10(3276) - np.array(loss_db)
    np.testing.assert_allclose(actual, exact, atol=1e-3, rtol=0.0)
    np.testing.assert_allclose(
        exact, [-61.8025, -74.0420, -91.3434, -121.3741], atol=5e-5, rtol=0.0
    )


def test_T_RAD_01_sinr_vd2():
    rsrp_dbm = np.array([[-70.0, -80.0]], dtype=np.float64)
    half_load = sinr_matrix(rsrp_dbm, np.array([1.0, 0.5]), 30.0, 9.0)
    no_load = sinr_matrix(rsrp_dbm, np.array([1.0, 0.0]), 30.0, 9.0)
    full_load = sinr_matrix(rsrp_dbm, np.array([1.0, 1.0]), 30.0, 9.0)
    noise = 10 ** ((-174 + 10 * log10(30_000) + 9) / 10)
    exact_sinr = [10 * log10(1e-7 / (u * 1e-8 + noise)) for u in (0.5, 0, 1)]
    actual_sinr = [result[0, 0] for result in (half_load, no_load, full_load)]
    np.testing.assert_allclose(actual_sinr, exact_sinr, atol=1e-3, rtol=0)
    np.testing.assert_allclose(exact_sinr, [13.0095, 50.2288, 9.9996], atol=5e-5, rtol=0)

    sinr_values = np.array([-11.0, -10.0, 0.0, 10.0, 20.0, 25.0], dtype=np.float64)
    eta = spectral_eff(sinr_values, 0.6, -10.0, 4.4)
    exact_eta = [0 if d < -10 else min(4.4, 0.6 * log2(1 + 10 ** (d / 10)))
                 for d in sinr_values]
    np.testing.assert_allclose(eta, exact_eta, atol=1e-6, rtol=0)
    np.testing.assert_allclose(
        exact_eta, [0, 0.082502, 0.6, 2.075659, 3.994927, 4.4], atol=5e-7, rtol=0
    )
