"""Deterministic InH-Office median path loss and seeded spatial fading."""

from typing import Mapping, Sequence

import numpy as np
from numpy.random import Generator
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.propagation.fields import build_fields, normal_cdf, p_los, path_loss, sample_fields
from energy5g_sim.scenario.config import ScenarioConfig


class InHOfficeChannel:
    def __init__(self, cfg: ScenarioConfig | None = None) -> None:
        self._cfg = cfg
        self._fields: dict[str, NDArray[np.float64]] | None = None

    def reset(self, cfg: ScenarioConfig, rngs: Mapping[str, Sequence[Generator]]) -> None:
        self._cfg = cfg
        self._fields = build_fields(cfg, rngs)

    def median_loss_db(
        self,
        cell_pos_m: ArrayLike,
        ue_pos_m: ArrayLike,
    ) -> NDArray[np.float64]:
        cfg = self._require_cfg()
        _, _, d2d, d3d = self._distances(cell_pos_m, ue_pos_m)
        pl_los, pl_nlos = path_loss(d3d, cfg.layer_carrier_ghz[0])
        return np.where(p_los(d2d) >= 0.5, pl_los, pl_nlos).astype(np.float64, copy=False)

    def loss_db(
        self,
        cell_pos_m: ArrayLike,
        ue_pos_m: ArrayLike,
    ) -> tuple[NDArray[np.float64], NDArray[np.bool_]]:
        cfg = self._require_cfg()
        if self._fields is None:
            raise RuntimeError("reset must be called before loss_db")
        cell_pos, ue_pos, d2d, d3d = self._distances(cell_pos_m, ue_pos_m)
        if cell_pos.shape[0] != self._fields["field_los"].shape[0]:
            raise ValueError("cell_pos_m must match the number of channel fields")
        pl_los, pl_nlos = path_loss(d3d, cfg.layer_carrier_ghz[0])
        xi_los, xi_sf_los, xi_sf_nlos = sample_fields(cfg, self._fields, ue_pos)
        los = (normal_cdf(xi_los) < p_los(d2d)).astype(np.bool_, copy=False)
        sf_db = np.where(los, 3.0 * xi_sf_los, 8.03 * xi_sf_nlos)
        return (np.where(los, pl_los, pl_nlos) + sf_db).astype(np.float64), los

    def _require_cfg(self) -> ScenarioConfig:
        if self._cfg is None:
            raise RuntimeError("channel configuration is not set")
        return self._cfg

    @staticmethod
    def _distances(cell_pos_m: ArrayLike, ue_pos_m: ArrayLike):
        cell_pos = np.asarray(cell_pos_m, dtype=np.float64)
        ue_pos = np.asarray(ue_pos_m, dtype=np.float64)
        if (
            cell_pos.ndim != 2
            or cell_pos.shape[1] != 3
            or ue_pos.ndim != 2
            or ue_pos.shape[1] != 3
        ):
            raise ValueError("cell_pos_m and ue_pos_m must have shape (N, 3) and (M, 3)")
        dx = ue_pos[:, None, 0] - cell_pos[None, :, 0]
        dy = ue_pos[:, None, 1] - cell_pos[None, :, 1]
        dz = ue_pos[:, None, 2] - cell_pos[None, :, 2]
        d2d = np.hypot(dx, dy)
        d3d = np.sqrt(d2d * d2d + dz * dz)
        return cell_pos, ue_pos, d2d, d3d
