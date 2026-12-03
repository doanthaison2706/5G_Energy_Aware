import numpy as np

from energy5g_sim.link import rsrp_from_loss, sinr_matrix, spectral_eff
from energy5g_sim.state import Mode


def test_T_RAD_01_spectral_efficiency_is_monotone():
    sinr_db = np.linspace(-20.0, 30.0, 101, dtype=np.float64)
    eta = spectral_eff(sinr_db, 0.6, -10.0, 4.4)
    assert np.all(np.diff(eta) >= 0.0)


def test_T_RAD_01_sleeping_cell_adds_no_interference():
    rsrp_dbm = np.array([[-70.0, np.nan]], dtype=np.float64)
    sinr_db = sinr_matrix(rsrp_dbm, np.array([0.0, 1.0]), 30.0, 9.0)
    expected_db = -70.0 - (-174.0 + 10.0 * np.log10(30_000.0) + 9.0)
    np.testing.assert_allclose(sinr_db[0, 0], expected_db, rtol=1e-12)
    assert np.isnan(sinr_db[0, 1])


def test_T_RAD_01_rsrp_is_nan_for_sleep_and_waking_cells():
    rsrp_dbm = rsrp_from_loss(
        np.array([23.0, 23.0, 23.0]),
        np.array([Mode.on, Mode.sleep, Mode.waking]),
        273,
        np.zeros((2, 3), dtype=np.float64),
    )
    assert rsrp_dbm.dtype == np.float64
    assert np.isfinite(rsrp_dbm[:, 0]).all()
    assert np.isnan(rsrp_dbm[:, 1:]).all()
