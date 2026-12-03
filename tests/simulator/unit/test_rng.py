from dataclasses import FrozenInstanceError

import numpy as np
import pytest
from numpy.random import PCG64, Generator, SeedSequence

from energy5g_sim.kernel.rng import RandomStreams, make_streams

SCALAR_NAMES = ("ue_pos", "ue_heading", "load_level")
FIELD_NAMES = ("field_los", "field_sf_los", "field_sf_nlos")


def _draw(streams: RandomStreams, *, reverse: bool = False) -> dict:
    draws = [(name, getattr(streams, name)) for name in SCALAR_NAMES]
    draws += [
        (f"{name}[{index}]", rng)
        for name in FIELD_NAMES
        for index, rng in enumerate(getattr(streams, name))
    ]
    if reverse:
        draws.reverse()
    return {name: rng.random(8).tobytes() for name, rng in draws}


def test_T_RNG_01_same_seed_is_bit_exact_across_draw_orders():
    original = _draw(make_streams(11, 12))
    assert _draw(make_streams(np.int64(11), 12), reverse=True) == original
    changed_seed = _draw(make_streams(12, 12))
    assert all(samples != changed_seed[name] for name, samples in original.items())


def test_T_RNG_01_generators_match_the_seed_sequence_tree():
    seed = 23
    children = SeedSequence(seed).spawn(6)
    streams = make_streams(seed, 12)

    for name, child in zip(SCALAR_NAMES, children[:3], strict=True):
        actual = getattr(streams, name)
        expected = Generator(PCG64(child))
        assert actual.random(10).tobytes() == expected.random(10).tobytes()

    field_generators = []
    for name, child in zip(FIELD_NAMES, children[3:], strict=True):
        actual = getattr(streams, name)
        expected = child.spawn(12)
        assert len(actual) == len(expected) == 12
        for rng, cell in zip(actual, expected, strict=True):
            assert isinstance(rng, Generator)
            assert rng.random(10).tobytes() == Generator(PCG64(cell)).random(10).tobytes()
        field_generators.extend(actual)
    assert len({id(generator) for generator in field_generators}) == 36


def test_T_RNG_01_appending_streams_preserves_the_first_six():
    original = SeedSequence(23).spawn(6)
    extended = SeedSequence(23).spawn(7)
    for left, right in zip(original, extended[:6], strict=True):
        assert left.spawn_key == right.spawn_key
        assert Generator(PCG64(left)).random(10).tobytes() == (
            Generator(PCG64(right)).random(10).tobytes()
        )


@pytest.mark.parametrize("seed", [True, np.bool_(False), "11", 11.0, None])
def test_T_RNG_01_seed_rejects_non_integers(seed):
    with pytest.raises(TypeError, match="seed"):
        make_streams(seed, 1)


@pytest.mark.parametrize("seed", [-1, np.int64(-1)])
def test_T_RNG_01_seed_rejects_negative_values(seed):
    with pytest.raises(ValueError, match="seed"):
        make_streams(seed, 1)


@pytest.mark.parametrize("count", [True, "12", 12.0, np.int64(12)])
def test_T_RNG_01_cell_count_rejects_non_integers(count):
    with pytest.raises(TypeError, match="n_cells"):
        make_streams(0, count)


def test_T_RNG_01_cell_count_rejects_negative_values():
    with pytest.raises(ValueError, match="n_cells"):
        make_streams(0, -1)


def test_T_RNG_01_zero_cells_and_frozen_streams():
    streams = make_streams(0, 0)
    assert streams.field_los == streams.field_sf_los == streams.field_sf_nlos == ()
    with pytest.raises(FrozenInstanceError):
        streams.ue_pos = streams.ue_heading


def test_T_RNG_02_streams_do_not_use_numpy_global_rng(monkeypatch):
    def reject_global_rng(*args, **kwargs):
        raise AssertionError("numpy.random global RNG must not be used")

    for name in dir(np.random):
        value = getattr(np.random, name)
        if not name.startswith("_") and callable(value) and not isinstance(value, type):
            monkeypatch.setattr(np.random, name, reject_global_rng)

    streams = make_streams(41, 2)
    draws = _draw(streams)
    assert len(draws) == 9
    assert all(len(sample) == 8 * np.dtype(np.float64).itemsize for sample in draws.values())
