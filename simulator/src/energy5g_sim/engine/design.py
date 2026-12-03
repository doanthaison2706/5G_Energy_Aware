"""Deterministic harmonic-mean design rate for an Indoor channel."""

from typing import Protocol

import numpy as np
from numpy.typing import ArrayLike

from energy5g_sim.kernel.errors import ConfigError
from energy5g_sim.link import rsrp_from_loss, sinr_matrix, spectral_eff
from energy5g_sim.propagation.channel import InHOfficeChannel
from energy5g_sim.propagation.fields import place_cells
from energy5g_sim.scenario.config import ScenarioConfig
from energy5g_sim.state import Mode


class MedianLossChannel(Protocol):
    def median_loss_db(self, cell_pos_m: ArrayLike, ue_pos_m: ArrayLike) -> ArrayLike: ...


_CACHE: dict[tuple[str, type], tuple[float, float]] = {}


def design_rate(
    cfg: ScenarioConfig,
    channel: MedianLossChannel | None = None,
) -> tuple[float, float]:
    model = InHOfficeChannel(cfg) if channel is None else channel
    key = (cfg.cfg_hash, type(model))
    if key in _CACHE:
        return _CACHE[key]

    cell_pos = place_cells(cfg)
    x = (np.arange(200, dtype=np.float64) + 0.5) * cfg.room_size_m[0] / 200.0
    y = (np.arange(50, dtype=np.float64) + 0.5) * cfg.room_size_m[1] / 50.0
    xx, yy = np.meshgrid(x, y, indexing="ij")
    ue_pos = np.column_stack(
        (xx.ravel(), yy.ravel(), np.full(xx.size, cfg.ue_group_h_ut_m[0], dtype=np.float64))
    )
    loss_db = np.asarray(model.median_loss_db(cell_pos, ue_pos), dtype=np.float64)
    tx_dbm = np.full(cell_pos.shape[0], cfg.layer_tx_max_dbm[0], dtype=np.float64)
    mode = np.full(cell_pos.shape[0], Mode.on, dtype=np.int8)
    rsrp = rsrp_from_loss(tx_dbm, mode, cfg.n_rb, loss_db)
    sinr = sinr_matrix(
        rsrp,
        np.full(cell_pos.shape[0], cfg.design_peak_prb_ratio, dtype=np.float64),
        cfg.scs_khz,
        cfg.nf_db,
    )
    eta_by_cell = spectral_eff(sinr, cfg.se_alpha, cfg.se_snr_min_db, cfg.se_max_bps_hz)
    serving = np.argmax(rsrp, axis=1)
    eta = eta_by_cell[np.arange(ue_pos.shape[0]), serving]
    if not np.isfinite(eta).all() or np.any(eta <= 0.0):
        raise ConfigError("design grid contains a point with zero spectral efficiency")

    eta_h = float(eta.size / np.sum(1.0 / eta, dtype=np.float64))
    r_design_bps = float(
        cfg.design_peak_prb_ratio
        * cfg.n_rb
        * 12.0
        * cfg.scs_khz
        * 1000.0
        * eta_h
        / cfg.design_ue_per_trxp
    )
    _CACHE[key] = (eta_h, r_design_bps)
    return _CACHE[key]
