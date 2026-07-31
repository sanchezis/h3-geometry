"""Unit tests for cell compaction."""

import h3

from h3_geometry.config import RES, CELL_COL
from h3_geometry.sample import frame
from h3_geometry.ops import compact, group_cells


def test_compact_full_disk_shrinks_and_roundtrips():
    import numpy as np
    rng = np.random.default_rng(0)
    c = h3.latlng_to_cell(39.4699, -0.3763, RES)
    cells = set(h3.grid_disk(c, 6))
    data = frame(rng, "COLT", cells)

    comp = compact(data, ("COLT",), group_cols=["carrier"])
    assert len(comp) < len(cells)
    assert comp["res"].min() >= RES - 2
    assert set(h3.uncompact_cells(comp[CELL_COL], RES)) == cells


def test_compact_covers_only_input_cells(df):
    key = ("ES", "COLT", df.loc[df.carrier == "COLT", "kgi"].iloc[0])
    comp = compact(df, key)
    cells = set(group_cells(df, key))
    assert set(h3.uncompact_cells(comp[CELL_COL], RES)) == cells
