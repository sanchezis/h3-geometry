"""Integration: reproduces the exact notebook numbers with seed=11.

Geometric coverage (COLT/TESA) at carrier level; the polygon output is
grouped by ``iso2 + carrier + kgi``.
"""

import pytest

import h3

from h3_geometry.config import RES, CELL_COL
from h3_geometry.sample import sample_df
from h3_geometry.ops import (
    group_cells, key_counts, overlap, dissolve_info,
    fill_holes, compact,
)
from h3_geometry.polygons import group_to_polygons

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def pipeline():
    """Runs the full pipeline once for the whole suite."""
    df = sample_df(seed=11)
    df_filled = fill_holes(df, ("COLT",), group_cols=["carrier"])
    df_filled = fill_holes(df_filled, ("TESA",), group_cols=["carrier"])
    return df, df_filled


def test_counts_and_overlap(pipeline):
    df, _ = pipeline
    counts = key_counts(df, group_cols=["carrier"])
    assert counts.to_dict() == {"COLT": 1627, "TESA": 1677}
    assert len(overlap(df, ("COLT",), ("TESA",), group_cols=["carrier"])) == 231


def test_holes(pipeline):
    df, _ = pipeline
    p_colt = dissolve_info(df, ("COLT",), group_cols=["carrier"])
    p_tesa = dissolve_info(df, ("TESA",), group_cols=["carrier"])
    assert sum(len(p.holes) for p in p_colt) == 6
    assert sum(len(p.holes) for p in p_tesa) == 4


def test_fill(pipeline):
    df, df_filled = pipeline
    colt = set(group_cells(df, ("COLT",), group_cols=["carrier"]))
    tesa = set(group_cells(df, ("TESA",), group_cols=["carrier"]))
    colt_f = set(group_cells(df_filled, ("COLT",), group_cols=["carrier"]))
    tesa_f = set(group_cells(df_filled, ("TESA",), group_cols=["carrier"]))
    assert len(colt_f) - len(colt) == 42
    assert len(tesa_f) - len(tesa) == 28
    assert df_filled["patch"].sum() == 42 + 28


def test_compact_colt_filled(pipeline):
    df, df_filled = pipeline
    comp = compact(df_filled, ("COLT",), group_cols=["carrier"])
    assert len(comp) == 229
    assert comp["res"].min() >= RES - 3
    assert set(h3.uncompact_cells(comp[CELL_COL], RES)) == set(
        group_cells(df_filled, ("COLT",), group_cols=["carrier"])
    )


def test_polygon_output(pipeline):
    df, df_filled = pipeline
    poly = group_to_polygons(df_filled)
    assert len(poly) == 4  # 2 kgi x 2 carriers
    assert set(poly["carrier"]) == {"COLT", "TESA"}
    assert set(poly["kgi"]) == {"KEY+Valencia", "RB+Valencia"}
    for geom in poly["geometry"]:
        assert geom.is_valid
        assert len(geom.geoms) >= 1
    assert poly["n_cells"].sum() == len(df_filled)
