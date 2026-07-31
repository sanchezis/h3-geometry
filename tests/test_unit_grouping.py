"""Unit tests for grouping and the value threshold."""

import numpy as np
import pandas as pd
import pytest

import h3

from h3_geometry.config import RES, CELL_COL, VALUE_COL
from h3_geometry.sample import frame
from h3_geometry.ops import group_cells, key_counts, keys_of
from h3_geometry.backend import require_cols


def test_group_cells_matches_manual_mask(df):
    key = ("ES", "COLT", df.loc[df.carrier == "COLT", "kgi"].iloc[0])
    got = set(group_cells(df, key))
    mask = ((df.iso2 == key[0]) & (df.carrier == key[1]) &
            (df.kgi == key[2]) & (df[VALUE_COL] >= 1.0))
    assert got == set(df.loc[mask, CELL_COL])


def test_group_cells_unknown_key_is_empty(df):
    assert len(group_cells(df, ("XX", "YY", "ZZ"))) == 0


def test_key_counts_groups_by_full_key(df):
    counts = key_counts(df)
    assert set(counts.index) == set(keys_of(df))
    assert all(isinstance(k, tuple) and len(k) == 3 for k in counts.index)


def test_min_value_enlarges_set():
    rng = np.random.default_rng(0)
    c = h3.latlng_to_cell(39.47, -0.376, RES)
    cells = set(h3.grid_disk(c, 2))
    data = frame(rng, "COLT", cells)
    extra = sorted(set(h3.grid_disk(c, 3)) - cells)[:3]
    data = pd.concat([
        data,
        pd.DataFrame({"iso2": "ES", "carrier": "COLT",
                      "kgi": data.kgi.iloc[0],
                      CELL_COL: extra, VALUE_COL: 0.6}),
    ], ignore_index=True)

    key = ("ES", "COLT", data.kgi.iloc[0])
    full = set(group_cells(data, key, min_value=1.0))
    soft = set(group_cells(data, key, min_value=0.5))
    assert full < soft  # at 0.5 the coverage is a larger set


def test_require_cols_raises_with_message(df):
    with pytest.raises(KeyError):
        require_cols(df, ["carrier", "no_existe"])
