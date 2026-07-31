"""Shared fixtures: seed-11 dataset, disks with known overlap and a punched disk."""

import numpy as np
import pandas as pd
import pytest
import h3

from h3_geometry.config import RES
from h3_geometry.sample import frame, sample_df


@pytest.fixture(scope="session")
def sample():
    """Complete dataset with the notebook RNG (seed 11)."""
    return sample_df(seed=11)


@pytest.fixture
def df(sample):
    return sample.copy()


@pytest.fixture
def disks():
    """Two close H3 res-11 disks with known overlap, as a real df."""
    rng = np.random.default_rng(0)
    c_a = h3.latlng_to_cell(39.4699, -0.3763, RES)
    c_b = h3.latlng_to_cell(39.4729, -0.3713, RES)
    a = set(h3.grid_disk(c_a, 4))
    b = set(h3.grid_disk(c_b, 4))
    data = pd.concat([frame(rng, "COLT", a), frame(rng, "TESA", b)],
                     ignore_index=True)
    return data, a, b


@pytest.fixture
def punched():
    """Disk with a punched hole: 1 component, 1 hole, known fill."""
    rng = np.random.default_rng(1)
    c = h3.latlng_to_cell(39.4699, -0.3763, RES)
    cells = set(h3.grid_disk(c, 5))
    hole = None
    for hc in rng.permutation(sorted(cells)):
        if set(h3.grid_disk(hc, 1 + 1)) <= cells:
            hole = set(h3.grid_disk(hc, 1))
            cells -= hole
            break
    assert hole is not None, "could not punch a hole in the disk"
    return frame(rng, "COLT", cells), cells, hole
