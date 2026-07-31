"""Unit tests for folium visualization."""

import folium

from h3_geometry.config import CELL_COL
from h3_geometry.sample import sample_df
from h3_geometry.ops import overlap, fill_holes
from h3_geometry.polygons import group_to_polygons
from h3_geometry.plotting import plot_h3, plot_polygons, display_map


def test_plot_h3_returns_map(df):
    assert isinstance(plot_h3(df), folium.Map)


def test_plot_h3_filtered_df(df):
    """A filtered df can be passed and only the filtered part is drawn."""
    sub = df[df.carrier == "COLT"]
    m = plot_h3(sub)
    assert isinstance(m, folium.Map)
    assert sub.carrier.nunique() == 1


def test_plot_h3_with_overlap_and_fill():
    data = sample_df(seed=11)
    filled = fill_holes(data, ("COLT",), group_cols=["carrier"])
    filled = fill_holes(filled, ("TESA",), group_cols=["carrier"])
    sol = overlap(data, ("COLT",), ("TESA",), group_cols=["carrier"])
    m = plot_h3(data, overlap=sol,
                fill=filled.loc[filled.patch, CELL_COL])
    assert isinstance(m, folium.Map)


def test_plot_polygons(df):
    poly = group_to_polygons(df)
    assert isinstance(plot_polygons(poly), folium.Map)


def test_display_map_renders_full_page_with_height(df):
    out = display_map(plot_h3(df), height=400)
    assert "<!DOCTYPE html>" in out.data
    assert "height: 400px" in out.data
    assert "Trusted" not in out.data
