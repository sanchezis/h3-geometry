"""Folium visualization of H3 cells and polygons (geometry columns).

``plot_h3`` accepts any df (filtered or complete): it draws one layer per
key group and optional overlap and fill layers. ``plot_polygons`` plots
a df with a ``geometry`` (MultiPolygon) column without depending on geopandas.
"""

import itertools

import numpy as np
import folium
import h3

from .config import (
    GROUP_COLS, CELL_COL, VALUE_COL, DEFAULT_MIN_VALUE, PALETTE, COLORS,
)
from .backend import to_frame, require_cols

__all__ = ["feature", "layer", "plot_h3", "plot_polygons", "display_map"]


def feature(cell, props=None):
    """GeoJSON feature of an H3 cell (closed polygon in lon/lat)."""
    b = h3.cell_to_boundary(cell)
    ring = [[round(lon, 6), round(lat, 6)] for lat, lon in b]
    ring.append(ring[0])
    return {"type": "Feature", "properties": props or {},
            "geometry": {"type": "Polygon", "coordinates": [ring]}}


def layer(m, cells, name, color, opacity=0.45, show=True, fill=True):
    """Adds a GeoJson layer with the H3 cells *cells*."""
    fc = {"type": "FeatureCollection",
          "features": [feature(c) for c in cells]}
    folium.GeoJson(
        fc, name=name, show=show,
        style_function=lambda f, c=color, o=opacity, fl=fill: {
            "color": c, "weight": 0.4,
            "fillColor": c, "fill": fl, "fillOpacity": o,
        },
    ).add_to(m)


def _color_for(key, colors, pool):
    """Color for *key*: lookup by full tuple or by any component."""
    colors = colors or {}
    col = colors.get(key)
    if col is None:
        for k, v in colors.items():
            if isinstance(k, str) and k in key:
                col = v
                break
    return col or next(pool)


def plot_h3(df, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
            cell_col=CELL_COL, value_col=VALUE_COL, colors=None,
            opacity=0.45, scroll_zoom=False, tiles="cartodbpositron",
            zoom_start=14, fit=True, overlap=None, fill=None):
    """Plots H3 cells of a df (filtered or complete); one layer per group.

    Optional parameters:
      overlap : iterable of cells for the "Overlap" layer.
      fill    : iterable of cells for the "Fill" layer.
    Returns the folium map.
    """
    df = to_frame(df)
    require_cols(df, [*group_cols, cell_col, value_col])
    df = df.loc[df[value_col] >= min_value]
    cells = df[cell_col].dropna().unique()
    if len(cells) == 0:
        raise ValueError(f"no cells in column {cell_col!r}")

    lats, lons = zip(*(h3.cell_to_latlng(c) for c in cells))
    center = (float(np.mean(lats)), float(np.mean(lons)))

    m = folium.Map(location=center, zoom_start=zoom_start, tiles=tiles,
                   prefer_canvas=True,
                   scrollWheelZoom=scroll_zoom,
                   touchZoom=scroll_zoom,
                   doubleClickZoom=scroll_zoom)

    pool = itertools.cycle(PALETTE)
    for key, sub in df.groupby(list(group_cols), sort=True):
        col = _color_for(tuple(key) if isinstance(key, tuple) else key,
                         colors, pool)
        label = "/".join(map(str, key))
        layer(m, sub[cell_col].unique(), label, col, opacity)

    if overlap is not None:
        layer(m, list(overlap), "Overlap", COLORS.get("OVERLAP", "#4daf4a"), 0.6)
    if fill is not None:
        layer(m, list(fill), "Fill", COLORS.get("FILL", "#984ea3"), 0.6)

    if fit:
        m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])
    folium.LayerControl(collapsed=False).add_to(m)
    return m


def _geom_bounds(series):
    """Bounding box (minx, miny, maxx, maxy) of a Series of geometries."""
    bounds = series.map(lambda g: g.bounds)
    return (
        bounds.map(lambda b: b[0]).min(),
        bounds.map(lambda b: b[1]).min(),
        bounds.map(lambda b: b[2]).max(),
        bounds.map(lambda b: b[3]).max(),
    )


def plot_polygons(poly_df, label_cols=GROUP_COLS, colors=None, opacity=0.4,
                  scroll_zoom=False, tiles="cartodbpositron", zoom_start=14,
                  fit=True):
    """Folium map of a df with a ``geometry`` (MultiPolygon) column.

    One layer per row, with tooltip of the label columns.
    """
    poly_df = to_frame(poly_df)
    require_cols(poly_df, ["geometry"])
    minx, miny, maxx, maxy = _geom_bounds(poly_df["geometry"])
    center = [(miny + maxy) / 2, (minx + maxx) / 2]

    m = folium.Map(location=center, zoom_start=zoom_start, tiles=tiles,
                   prefer_canvas=True,
                   scrollWheelZoom=scroll_zoom,
                   touchZoom=scroll_zoom,
                   doubleClickZoom=scroll_zoom)

    pool = itertools.cycle(PALETTE)
    for _, row in poly_df.iterrows():
        if label_cols:
            key = tuple(row[c] for c in label_cols)
            label = "/".join(map(str, key))
        else:
            key, label = None, "polygon"
        col = _color_for(key, colors, pool)
        folium.GeoJson(
            {"type": "Feature",
             "properties": {"name": label},
             "geometry": row["geometry"].__geo_interface__},
            name=label,
            style_function=lambda f, c=col: {
                "color": c, "weight": 1,
                "fillColor": c, "fillOpacity": opacity,
            },
        ).add_to(m)

    if fit:
        m.fit_bounds([[miny, minx], [maxy, maxx]])
    folium.LayerControl(collapsed=False).add_to(m)
    return m


def display_map(m, height=550):
    """Returns an ``IPython.display.HTML`` rendering *m* as a full page.

    VS Code's notebook renderer often blanks folium's nested ``srcdoc``
    iframe; rendering the page directly avoids that. An explicit pixel
    ``height`` is injected so the map never collapses in a content-sized
    container.
    """
    from IPython.display import HTML

    name = m.get_name()
    html = m.get_root().render().replace(
        "</head>",
        f"<style>#{name} {{ height: {height}px !important; }}</style></head>",
    )
    return HTML(html)
