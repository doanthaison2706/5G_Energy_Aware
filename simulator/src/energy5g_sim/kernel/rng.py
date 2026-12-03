from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.random import PCG64, Generator, SeedSequence


@dataclass(frozen=True)
class RandomStreams:
    ue_pos: Generator
    ue_heading: Generator
    load_level: Generator
    field_los: tuple[Generator, ...]
    field_sf_los: tuple[Generator, ...]
    field_sf_nlos: tuple[Generator, ...]


def make_streams(seed: int | np.integer[Any], n_cells: int) -> RandomStreams:
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise TypeError("seed must be an integer")
    if seed < 0:
        raise ValueError("seed must be non-negative")
    if isinstance(n_cells, bool) or not isinstance(n_cells, int):
        raise TypeError("n_cells must be an int")
    if n_cells < 0:
        raise ValueError("n_cells must be non-negative")

    root = SeedSequence(seed)
    # Append new streams only at the end to preserve existing spawn keys.
    ue_pos, ue_heading, load_level, field_los, field_sf_los, field_sf_nlos = root.spawn(6)
    return RandomStreams(
        ue_pos=Generator(PCG64(ue_pos)),
        ue_heading=Generator(PCG64(ue_heading)),
        load_level=Generator(PCG64(load_level)),
        field_los=tuple(Generator(PCG64(cell)) for cell in field_los.spawn(n_cells)),
        field_sf_los=tuple(Generator(PCG64(cell)) for cell in field_sf_los.spawn(n_cells)),
        field_sf_nlos=tuple(Generator(PCG64(cell)) for cell in field_sf_nlos.spawn(n_cells)),
    )
