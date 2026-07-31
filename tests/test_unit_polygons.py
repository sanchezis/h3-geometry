"""Unit tests for MultiPolygon output (shapefile-ready) and export."""

import pytest
from shapely.geometry import MultiPolygon

from h3_geometry.ops import group_cells, key_counts
from h3_geometry.polygons import group_to_polygons, to_shapefile


def _iter_xy(geom):
    for poly in geom.geoms:
        for x, y in poly.exterior.coords:
            yield x, y


def test_group_to_polygons_one_row_per_group(df):
    poly = group_to_polygons(df)
    assert len(poly) == len(key_counts(df))
    assert {"iso2", "carrier", "kgi", "n_cells", "geometry"} <= set(poly.columns)
    for _, row in poly.iterrows():
        assert isinstance(row.geometry, MultiPolygon)
        assert row.n_cells == len(group_cells(df, (row.iso2, row.carrier, row.kgi)))


def test_group_to_polygons_lonlat_order(df):
    """Coordinates in (lon, lat): negative lon in Valencia, lat in [0, 90]."""
    poly = group_to_polygons(df)
    for geom in poly.geometry:
        for x, y in _iter_xy(geom):
            assert -180 <= x <= 180
            assert -90 <= y <= 90
        lons = [x for x, _ in _iter_xy(geom)]
        assert min(lons) < 0  # Valencia is west of the prime meridian


def test_fill_true_vs_false_holes(punched):
    data, cells, hole = punched
    filled = group_to_polygons(data, ("COLT",), group_cols=["carrier"], fill=True)
    holed = group_to_polygons(data, ("COLT",), group_cols=["carrier"], fill=False)

    assert filled.geometry.iloc[0].area > holed.geometry.iloc[0].area
    assert not any(p.interiors for p in filled.geometry.iloc[0].geoms)
    assert any(p.interiors for p in holed.geometry.iloc[0].geoms)


def test_to_shapefile_requires_geopandas(df, tmp_path):
    poly = group_to_polygons(df)
    try:
        import geopandas  # noqa: F401
        has_gpd = True
    except ImportError:
        has_gpd = False

    if has_gpd:
        to_shapefile(poly, tmp_path / "polys.shp")
        assert (tmp_path / "polys.shp").exists()
    else:
        with pytest.raises(ImportError):
            to_shapefile(poly, tmp_path / "polys.shp")
