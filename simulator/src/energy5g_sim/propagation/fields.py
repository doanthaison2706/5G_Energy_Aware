"""Spatially correlated Gaussian fields for Indoor Office propagation."""

from functools import lru_cache
from typing import Mapping, Sequence

import numpy as np
from numpy.random import Generator
from numpy.typing import ArrayLike, NDArray

from energy5g_sim.kernel.errors import CoreInvariantError
from energy5g_sim.scenario.config import ScenarioConfig

G_M = 1.0
NX = 121
NY = 51
PX = 256
PY = 128
FIELD_NAMES = ("field_los", "field_sf_los", "field_sf_nlos")


@lru_cache(maxsize=2)
def _embedding_eigenvalues(d_cor_m: float) -> NDArray[np.float64]:
    x = np.minimum(np.arange(PX), PX - np.arange(PX)) * G_M
    y = np.minimum(np.arange(PY), PY - np.arange(PY)) * G_M
    covariance = np.exp(-np.hypot(x[:, None], y[None, :]) / d_cor_m)
    eigenvalues = np.fft.fft2(covariance).real.astype(np.float64, copy=False)
    if np.min(eigenvalues) < -1e-9:
        raise CoreInvariantError("circulant embedding has a negative eigenvalue")
    eigenvalues = np.maximum(eigenvalues, 0.0)
    eigenvalues.setflags(write=False)
    return eigenvalues


def build_correlated_field(rng: Generator, d_cor_m: float) -> NDArray[np.float64]:
    """Draw one (121, 51) unit-variance field using circulant embedding."""
    eigenvalues = _embedding_eigenvalues(float(d_cor_m))
    a = rng.standard_normal((PX, PY))
    b = rng.standard_normal((PX, PY))
    field = np.fft.fft2(np.sqrt(eigenvalues) * (a + 1j * b)).real / np.sqrt(PX * PY)
    return field[:NX, :NY].astype(np.float64, copy=False)


def build_fields(
    cfg: ScenarioConfig,
    rngs: Mapping[str, Sequence[Generator]],
) -> dict[str, NDArray[np.float64]]:
    n_cells = cfg.layout_rows * cfg.layout_sites_per_row * cfg.cells_per_site
    d_cor = {
        "field_los": 10.0,
        "field_sf_los": cfg.layer_sf_corr_dist_m[0][0],
        "field_sf_nlos": cfg.layer_sf_corr_dist_m[0][1],
    }
    fields = {}
    for name in FIELD_NAMES:
        generators = rngs[name]
        if len(generators) != n_cells:
            raise ValueError(f"{name} must contain one Generator per cell")
        fields[name] = np.stack(
            [build_correlated_field(rng, d_cor[name]) for rng in generators],
            axis=0,
        )
    return fields


def sample_field(
    field: ArrayLike,
    pos_xy_m: ArrayLike,
    d_cor_m: float,
) -> NDArray[np.float64]:
    """Bilinearly interpolate a field and restore its unit variance."""
    values_grid = np.asarray(field, dtype=np.float64)
    if values_grid.shape != (NX, NY):
        raise ValueError("field must be (121, 51)")
    i, j, weights = _interpolation_weights(np.asarray(pos_xy_m, dtype=np.float64))
    return _sample_grid(values_grid, i, j, weights, d_cor_m)


def _interpolation_weights(
    pos: NDArray[np.float64],
) -> tuple[NDArray[np.int32], NDArray[np.int32], NDArray[np.float64]]:
    if pos.ndim != 2 or pos.shape[1] != 2:
        raise ValueError("positions must be (M, 2)")
    if np.any((pos[:, 0] < 0.0) | (pos[:, 0] > 120.0)) or np.any(
        (pos[:, 1] < 0.0) | (pos[:, 1] > 50.0)
    ):
        raise ValueError("positions must be inside the Indoor room")

    x = pos[:, 0] / G_M
    y = pos[:, 1] / G_M
    i = np.minimum(np.floor(x).astype(np.int32), NX - 2)
    j = np.minimum(np.floor(y).astype(np.int32), NY - 2)
    fx = x - i
    fy = y - j
    weights = np.column_stack(
        ((1.0 - fx) * (1.0 - fy), fx * (1.0 - fy), (1.0 - fx) * fy, fx * fy)
    )
    return i, j, weights


@lru_cache(maxsize=3)
def _interpolation_covariance(d_cor_m: float) -> NDArray[np.float64]:
    diagonal = np.sqrt(2.0)
    distances = np.array(
        [
            [0.0, 1.0, 1.0, diagonal],
            [1.0, 0.0, diagonal, 1.0],
            [1.0, diagonal, 0.0, 1.0],
            [diagonal, 1.0, 1.0, 0.0],
        ],
        dtype=np.float64,
    )
    return np.exp(-distances / d_cor_m)


def _sample_grid(
    grid: NDArray[np.float64],
    i: NDArray[np.int32],
    j: NDArray[np.int32],
    weights: NDArray[np.float64],
    d_cor_m: float,
) -> NDArray[np.float64]:
    corners = np.stack(
        (grid[..., i, j], grid[..., i + 1, j], grid[..., i, j + 1], grid[..., i + 1, j + 1]),
        axis=-1,
    )
    variance = np.einsum("mi,ij,mj->m", weights, _interpolation_covariance(d_cor_m), weights)
    return np.sum(weights * corners, axis=-1) / np.sqrt(variance)


def sample_fields(
    cfg: ScenarioConfig,
    fields: Mapping[str, NDArray[np.float64]],
    ue_pos_m: ArrayLike,
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    pos = np.asarray(ue_pos_m, dtype=np.float64)
    i, j, weights = _interpolation_weights(pos[:, :2])
    los_cor, nlos_cor = cfg.layer_sf_corr_dist_m[0][:2]
    return (
        _sample_grid(fields["field_los"], i, j, weights, 10.0).T,
        _sample_grid(fields["field_sf_los"], i, j, weights, los_cor).T,
        _sample_grid(fields["field_sf_nlos"], i, j, weights, nlos_cor).T,
    )


def normal_cdf(z: ArrayLike) -> NDArray[np.float64]:
    """Vectorized standard-normal CDF using Abramowitz-Stegun 7.1.26."""
    values = np.asarray(z, dtype=np.float64)
    x = values / np.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * np.abs(x))
    polynomial = (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t
    erf = np.sign(x) * (1.0 - polynomial * np.exp(-(x * x)))
    return 0.5 * (1.0 + erf)


def place_cells(cfg: ScenarioConfig) -> NDArray[np.float64]:
    positions = [
        (cfg.layout_x0_m + site * cfg.layout_x_step_m, row_y, cfg.layer_h_bs_m[0])
        for row_y in cfg.layout_row_y_m
        for site in range(cfg.layout_sites_per_row)
        for _ in range(cfg.cells_per_site)
    ]
    return np.asarray(positions, dtype=np.float64)


def p_los(d2d_m: ArrayLike) -> NDArray[np.float64]:
    distance = np.asarray(d2d_m, dtype=np.float64)
    probability = np.where(
        distance <= 5.0,
        1.0,
        np.where(
            distance <= 49.0,
            np.exp(-(distance - 5.0) / 70.8),
            0.54 * np.exp(-(distance - 49.0) / 211.7),
        ),
    )
    return probability.astype(np.float64, copy=False)


def path_loss(d3d_m: ArrayLike, fc_ghz: float) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    distance = np.asarray(d3d_m, dtype=np.float64)
    if np.any((distance < 1.0) | (distance > 150.0)):
        raise CoreInvariantError("d3D is outside the path-loss model range [1, 150] m")
    pl_los = 32.4 + 17.3 * np.log10(distance) + 20.0 * np.log10(fc_ghz)
    pl_nlos_prime = 38.3 * np.log10(distance) + 17.30 + 24.9 * np.log10(fc_ghz)
    return pl_los.astype(np.float64), np.maximum(pl_los, pl_nlos_prime).astype(np.float64)
