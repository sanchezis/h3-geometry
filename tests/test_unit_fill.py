"""Unit tests for hole filling on the dataframe."""

import pandas as pd

import h3

from h3_geometry.config import CELL_COL, VALUE_COL
from h3_geometry.ops import fill_holes, fill_report, h3shape_to_polys


def test_fill_holes_returns_df_with_patch_rows(punched):
    data, cells, hole = punched
    out = fill_holes(data, ("COLT",), group_cols=["carrier"])

    assert isinstance(out, pd.DataFrame)
    assert "patch" in out.columns
    assert set(out.loc[out.patch, CELL_COL]) == hole
    assert out.loc[~out.patch, CELL_COL].nunique() == len(cells)
    for col in ["iso2", "carrier", "kgi", VALUE_COL]:
        assert col in out.columns


def test_fill_holes_idempotent(punched):
    data, cells, hole = punched
    once = fill_holes(data, ("COLT",), group_cols=["carrier"])
    twice = fill_holes(once, ("COLT",), group_cols=["carrier"])
    assert len(twice) == len(once)
    assert set(twice.loc[twice.patch, CELL_COL]) == hole


def test_fill_holes_removes_all_interiors(punched):
    data, cells, hole = punched
    out = fill_holes(data, ("COLT",), group_cols=["carrier"])
    filled = set(out[CELL_COL])
    polys = h3shape_to_polys(h3.cells_to_h3shape(list(filled)))
    assert sum(len(p.holes) for p in polys) == 0


def test_fill_report_prints_counts(punched, capsys):
    data, cells, hole = punched
    out = fill_holes(data, ("COLT",), group_cols=["carrier"])
    fill_report(data, out, group_cols=["carrier"])
    captured = capsys.readouterr().out
    assert "COLT" in captured
    assert "fill" in captured
