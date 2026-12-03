from pathlib import Path

import numpy as np

from energy5g_sim import load
from energy5g_sim.kernel.rng import make_streams
from energy5g_sim.propagation import build_correlated_field, sample_field, sample_fields


def test_T_FLD_01_statistics_with_2000_fields_per_family():
    streams = make_streams(3, 2000)
    field_families = (
        (streams.field_los, 10.0),
        (streams.field_sf_los, 10.0),
        (streams.field_sf_nlos, 6.0),
    )
    off_grid_pos = np.array([[50.25, 25.75]], dtype=np.float64)
    for generators, d_cor in field_families:
        node_values = np.empty(2000, dtype=np.float64)
        off_grid_values = np.empty(2000, dtype=np.float64)
        lag_values = {lag: np.empty(2000, dtype=np.float64) for lag in (1, 3, 6, 12)}
        for index, rng in enumerate(generators):
            field = build_correlated_field(rng, d_cor)
            node_values[index] = field[50, 25]
            for lag in lag_values:
                lag_values[lag][index] = field[50 + lag, 25]
            off_grid_values[index] = sample_field(field, off_grid_pos, d_cor)[0]

        assert 0.97 <= np.var(node_values, ddof=1) <= 1.03
        assert 0.92 <= np.var(off_grid_values, ddof=1) <= 1.08
        for lag, values in lag_values.items():
            actual = np.corrcoef(node_values, values)[0, 1]
            expected = np.exp(-lag / d_cor)
            assert abs(actual - expected) <= 0.03


def test_T_FLD_01_field_is_bit_exact_and_independent_of_draw_order():
    first_streams = make_streams(99, 1)
    first = {
        name: build_correlated_field(getattr(first_streams, name)[0], d_cor)
        for name, d_cor in (("field_los", 10.0), ("field_sf_los", 10.0), ("field_sf_nlos", 6.0))
    }
    second_streams = make_streams(99, 1)
    second = {}
    for name, d_cor in reversed(
        (("field_los", 10.0), ("field_sf_los", 10.0), ("field_sf_nlos", 6.0))
    ):
        second[name] = build_correlated_field(getattr(second_streams, name)[0], d_cor)
    for name in first:
        assert first[name].tobytes() == second[name].tobytes()


def test_T_FLD_01_batch_samples_match_per_cell_samples_bit_for_bit():
    cfg = load(Path(__file__).resolve().parents[3] / "configs/scenarios/indoor_train.json")
    streams = make_streams(7, 2)
    families = (("field_los", 10.), ("field_sf_los", 10.), ("field_sf_nlos", 6.))
    fields = {
        name: np.stack([build_correlated_field(rng, d) for rng in getattr(streams, name)])
        for name, d in families
    }
    positions = np.array([[0., 0.], [120., 50.], [12.25, 39.75]])
    for result, (name, d) in zip(sample_fields(cfg, fields, positions), families):
        expected = np.column_stack([sample_field(field, positions, d) for field in fields[name]])
        np.testing.assert_array_equal(result, expected)
