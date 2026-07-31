"""Conversion of H3 cells to shapely MultiPolygon geometries.

The geometries are returned in ``(lon, lat)`` order — shapely/GeoJSON/shapefile
convention (x=lon, y=lat) — ready for exporting to a shapefile.
"""

import h3
import pandas as pd
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

from .config import (
    GROUP_COLS, CELL_COL, VALUE_COL, DEFAULT_MIN_VALUE,
)
from .ops import h3shape_to_polys, group_cells, keys_of
from .backend import to_frame, require_cols

__all__ = ["ring_to_xy", "shape_to_multipolygon", "group_to_polygons",
           "to_shapefile"]


def ring_to_xy(ring):
    """Ring of ``(lat, lon)`` tuples -> list of ``(lon, lat)``."""
    return [(lon, lat) for lat, lon in ring]


def shape_to_multipolygon(shape, fill=False):
    """Converts a ``LatLngPoly``/``LatLngMultiPoly`` to a shapely ``MultiPolygon``.

    ``fill=True`` discards the holes (re-polygonizes only the outer rings);
    ``fill=False`` keeps them as interior rings.

    The components are merged with ``unary_union`` so the result is a valid
    ``MultiPolygon`` (components touching at a point stop being two invalid
    polygons and become one).
    """
    polys = h3shape_to_polys(shape)
    geoms = []
    for p in polys:
        if fill:
            geoms.append(Polygon(ring_to_xy(p.outer)))
        else:
            holes = [ring_to_xy(h) for h in p.holes]
            geoms.append(Polygon(ring_to_xy(p.outer), holes=holes))
    if not geoms:
        return MultiPolygon()
    merged = unary_union(geoms)
    if isinstance(merged, Polygon):
        merged = MultiPolygon([merged])
    return merged


def group_to_polygons(df, key=None, group_cols=GROUP_COLS,
                      min_value=DEFAULT_MIN_VALUE, cell_col=CELL_COL,
                      value_col=VALUE_COL, fill=True, res=None):
    """Returns **1 row per group**: original columns + ``n_cells`` + ``geometry``.

    The geometry is a ``MultiPolygon`` in ``(lon, lat)`` built with
    ``h3.cells_to_h3shape``. With ``fill=True`` (default) the holes are filled
    before converting to shapely. ``res`` is only used to re-polygonize; by
    default the dissolved shape is used directly.
    """
    df = to_frame(df)
    require_cols(df, [*group_cols, cell_col, value_col])
    keys = [_normalize(key) for key in ([key] if key is not None
                                        else keys_of(df, group_cols, min_value,
                                                     cell_col, value_col))]

    rows = []
    for k in keys:
        cells = group_cells(df, k, group_cols, min_value, cell_col, value_col)
        shape = h3.cells_to_h3shape(list(cells))
        geom = shape_to_multipolygon(shape, fill=fill)

        mask = _mask_key(df, k, group_cols) & (df[value_col].values >= min_value)
        row = df.loc[mask].iloc[0]
        meta = {c: row[c] for c in df.columns if c != cell_col}
        meta["n_cells"] = len(cells)
        meta["geometry"] = geom
        rows.append(meta)

    out = pd.DataFrame(rows)
    cols = [c for c in out.columns if c != "geometry"] + ["geometry"]
    return out[cols]


def to_shapefile(poly_df, path, crs="EPSG:4326"):
    """Exports the polygon df to a shapefile (requires geopandas installed)."""
    import importlib.util
    if importlib.util.find_spec("geopandas") is None:
        raise ImportError(
            "geopandas not installed; install it to export shapefiles "
            "(`pip install geopandas`)."
        )
    import geopandas as gpd
    gdf = gpd.GeoDataFrame(poly_df, geometry="geometry", crs=crs)
    gdf.to_file(path)
    print(f"shapefile written to {path} ({len(gdf)} rows)")


def _normalize(key):
    return key if isinstance(key, tuple) else (key,)


def _mask_key(df, key, group_cols):
    import numpy as np
    mask = np.ones(len(df), dtype=bool)
    for col, val in zip(group_cols, key):
        mask &= df[col].values == val
    return mask
