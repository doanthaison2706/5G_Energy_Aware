"""Shared RSRP, SINR, and spectral-efficiency calculations."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.state import Mode


def rsrp_from_loss(
    tx_dbm: ArrayLike,
    mode: ArrayLike,
    n_rb: int,
    loss_db: ArrayLike,
) -> NDArray[np.float64]:
    """Return per-UE, per-cell RSRP in dBm; non-on cells are NaN."""
    tx = np.asarray(tx_dbm, dtype=np.float64)
    modes = np.asarray(mode)
    loss = np.asarray(loss_db, dtype=np.float64)
    if tx.ndim != 1 or modes.shape != tx.shape or loss.ndim != 2 or loss.shape[1] != tx.size:
        raise ValueError("tx_dbm/mode must match the cell axis of loss_db")
    if isinstance(n_rb, bool) or not isinstance(n_rb, (int, np.integer)) or n_rb <= 0:
        raise ValueError("n_rb must be a positive integer")

    rsrp = tx[None, :] - 10.0 * np.log10(12.0 * n_rb) - loss
    return np.where(modes[None, :] == Mode.on, rsrp, np.nan).astype(np.float64, copy=False)


def sinr_matrix(
    rsrp_dbm: ArrayLike,
    u_prev: ArrayLike,
    scs_khz: float,
    nf_db: float,
) -> NDArray[np.float64]:
    """Return SINR in dB for each (UE, cell); NaN RSRP cells do not transmit."""
    rsrp = np.asarray(rsrp_dbm, dtype=np.float64)
    utilization = np.asarray(u_prev, dtype=np.float64)
    if rsrp.ndim != 2 or utilization.shape != (rsrp.shape[1],):
        raise ValueError("u_prev must have one value for each cell in rsrp_dbm")
    if np.isinf(rsrp).any():
        raise ValueError("rsrp_dbm must be finite or NaN for an inactive cell")
    if not np.isfinite(utilization).all() or scs_khz <= 0 or not np.isfinite(nf_db):
        raise ValueError("u_prev and noise parameters must be finite; scs_khz must be positive")

    active = ~np.isnan(rsrp)
    linear_mw = np.zeros(rsrp.shape, dtype=np.float64)
    linear_mw[active] = np.power(10.0, rsrp[active] / 10.0)
    weighted_mw = linear_mw * utilization[None, :]
    interference_mw = np.maximum(
        np.sum(weighted_mw, axis=1, keepdims=True) - weighted_mw,
        0.0,
    )
    noise_mw = np.power(
        10.0,
        (-174.0 + 10.0 * np.log10(scs_khz * 1000.0) + nf_db) / 10.0,
    )
    sinr_linear = linear_mw / (interference_mw + noise_mw)
    sinr_db = 10.0 * np.log10(sinr_linear, where=active, out=np.full(rsrp.shape, np.nan))
    return sinr_db.astype(np.float64, copy=False)


def spectral_eff(
    sinr_db: ArrayLike,
    se_alpha: float,
    se_snr_min_db: float,
    se_max_bps_hz: float,
) -> NDArray[np.float64]:
    """Return truncated-Shannon spectral efficiency in bit/s/Hz."""
    sinr = np.asarray(sinr_db, dtype=np.float64)
    sinr_linear = np.power(10.0, sinr / 10.0)
    efficiency = se_alpha * np.log2(1.0 + sinr_linear)
    return np.where(
        sinr < se_snr_min_db,
        0.0,
        np.minimum(efficiency, se_max_bps_hz),
    ).astype(np.float64, copy=False)
