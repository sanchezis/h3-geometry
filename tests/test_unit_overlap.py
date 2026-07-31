"""Unit tests for overlap between groups."""

import numpy as np
import pandas as pd
import pytest

import h3

from h3_geometry.config import RES, CELL_COL, VALUE_COL
from h3_geometry.sample import frame
from h3_geometry.ops import overlap


def test_overlap_known(disks):
    data, a, b = disks
    inter = set(overlap(data, ("COLT",), ("TESA",), group_cols=["carrier"]))
    assert inter == (a & b)


def test_overlap_empty():
    rng = np.random.default_rng(0)
    c1 = h3.latlng_to_cell(39.47, -0.376, RES)
    c2 = h3.latlng_to_cell(39.47, 2.0, RES)  # far away: no overlap
    data = pd.concat([frame(rng, "COLT", set(h3.grid_disk(c1, 2))),
                      frame(rng, "TESA", set(h3.grid_disk(c2, 2)))],
                     ignore_index=True)
    assert len(overlap(data, ("COLT",), ("TESA",), group_cols=["carrier"])) == 0


def test_overlap_threshold_changes_result(disks):
    data, a, b = disks
    low = sorted(b)[:4]
    data = pd.concat([
        data,
        pd.DataFrame({"iso2": "ES", "carrier": "LOW", "kgi": "KEY+Valencia",
                      CELL_COL: low, VALUE_COL: 0.6}),
    ], ignore_index=True)

    o1 = set(overlap(data, ("LOW",), ("TESA",), group_cols=["carrier"],
                     min_value=1.0))
    o5 = set(overlap(data, ("LOW",), ("TESA",), group_cols=["carrier"],
                     min_value=0.5))
    assert o1 == set()            # LOW has no cells with value >= 1.0
    assert o5 == set(low)         # at 0.5 the cells do enter the carrier set
