"""H3 operations on DataFrames.

Principle: the H3 cells always live in the dataframe column and the functions
receive ``(df, key)`` instead of loose lists/sets. The h3 API calls require
lists internally, but the source and the destination of the data is always
the dataframe.
"""

import numpy as np
import pandas as pd
import h3

from .config import (
    RES, GROUP_COLS, CELL_COL, VALUE_COL, DEFAULT_MIN_VALUE,
)
from .backend import to_frame, require_cols

__all__ = [
    "h3shape_to_polys", "group_cells", "key_counts", "keys_of",
    "overlap", "dissolve_info", "fill_holes", "fill_report", "compact",
]


def h3shape_to_polys(shape):
    """Normalizes the return of ``h3.cells_to_h3shape``.

    Returns a list of ``LatLngPoly``: the API returns a single ``LatLngPoly``
    (not iterable) or a ``LatLngMultiPoly`` (iterable).
    """
    return list(shape) if hasattr(shape, "__iter__") else [shape]


def _mask_key(df, key, group_cols):
    mask = np.ones(len(df), dtype=bool)
    for col, val in zip(group_cols, key):
        mask &= df[col].values == val
    return mask


def _normalize_key(key):
    return key if isinstance(key, tuple) else (key,)


def group_cells(df, key, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
                cell_col=CELL_COL, value_col=VALUE_COL):
    """Unique H3 cells of a ``(iso2, carrier, kgi)`` group with ``value >= min_value``."""
    df = to_frame(df)
    require_cols(df, [*group_cols, cell_col, value_col])
    key = _normalize_key(key)
    mask = _mask_key(df, key, group_cols) & (df[value_col].values >= min_value)
    return df.loc[mask, cell_col].dropna().unique()


def key_counts(df, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
               cell_col=CELL_COL, value_col=VALUE_COL):
    """Number of unique cells per group with ``value >= min_value``."""
    df = to_frame(df)
    require_cols(df, [*group_cols, cell_col, value_col])
    return (df.loc[df[value_col] >= min_value]
              .groupby(list(group_cols))[cell_col].nunique())


def keys_of(df, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
            cell_col=CELL_COL, value_col=VALUE_COL):
    """Keys (tuples) present in the df with ``value >= min_value``."""
    return [_normalize_key(k) for k in key_counts(df, group_cols, min_value,
                                                  cell_col, value_col).index]


def overlap(df, a, b, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
            cell_col=CELL_COL, value_col=VALUE_COL):
    """H3 cells of group ``a`` also present in group ``b``.

    ``group_cols`` allows partial granularity, e.g. ``["carrier"]`` for
    overlap at the operator level. Returns a ``Series`` with the cells.
    """
    ca = set(group_cells(df, _normalize_key(a), group_cols, min_value,
                         cell_col, value_col))
    cb = set(group_cells(df, _normalize_key(b), group_cols, min_value,
                         cell_col, value_col))
    return pd.Series(sorted(ca & cb), name=cell_col)


def dissolve_info(df, key, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
                  cell_col=CELL_COL, value_col=VALUE_COL):
    """Dissolves the cells of a group to polygon(s) and reports components/holes.

    Returns the list of ``LatLngPoly`` (useful to inspect ``outer``/``holes``).
    """
    cells = group_cells(df, _normalize_key(key), group_cols, min_value,
                        cell_col, value_col)
    polys = h3shape_to_polys(h3.cells_to_h3shape(list(cells)))
    n_holes = sum(len(p.holes) for p in polys)
    label = "/".join(map(str, _normalize_key(key)))
    print(f"{label}: {len(polys)} component(s), {n_holes} hole(s), "
          f"{len(cells)} cells")
    return polys


def fill_holes(df, key, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
               cell_col=CELL_COL, value_col=VALUE_COL, res=RES):
    """Fills the holes of a group and returns the df with the added rows.

    The fill cells are added as new rows with ``patch=True``, preserving
    ``iso2/carrier/kgi/value``. Previous rows keep ``patch=False`` (if the df
    already had the column, it is respected).
    """
    df = to_frame(df)
    require_cols(df, [*group_cols, cell_col, value_col])
    key = _normalize_key(key)
    cells = group_cells(df, key, group_cols, min_value, cell_col, value_col)
    polys = h3shape_to_polys(h3.cells_to_h3shape(list(cells)))

    filled = set()
    for p in polys:
        solid = h3.LatLngPoly(p.outer)  # without holes
        filled |= set(h3.h3shape_to_cells(solid, res))
    patch = sorted(filled - set(cells))

    out = df.copy()
    if "patch" not in out.columns:
        out["patch"] = False
    if not patch:
        return out

    mask = _mask_key(df, key, group_cols) & (df[value_col].values >= min_value)
    row = df.loc[mask].iloc[0]
    base = {c: row[c] for c in group_cols}
    base[value_col] = 1.0
    for c in df.columns:
        if c not in (*group_cols, value_col, cell_col, "patch"):
            base[c] = row[c]

    patch_df = pd.DataFrame({**base, cell_col: patch})
    patch_df["patch"] = True
    return pd.concat([out, patch_df], ignore_index=True)


def fill_report(df, df_filled, group_cols=GROUP_COLS,
                min_value=DEFAULT_MIN_VALUE, cell_col=CELL_COL,
                value_col=VALUE_COL):
    """Prints ``original -> fill (+patch)`` per group."""
    for key in keys_of(df, group_cols, min_value):
        n0 = len(set(group_cells(df, key, group_cols, min_value,
                                 cell_col, value_col)))
        n1 = len(set(group_cells(df_filled, key, group_cols, min_value,
                                 cell_col, value_col)))
        label = "/".join(map(str, key))
        print(f"{label}: {n0} -> {n1} (+{n1 - n0} fill)")


def compact(df, key, group_cols=GROUP_COLS, min_value=DEFAULT_MIN_VALUE,
            cell_col=CELL_COL, value_col=VALUE_COL):
    """Compacts the cells of a group; returns a df ``{h3cell, res}``."""
    cells = group_cells(df, _normalize_key(key), group_cols, min_value,
                        cell_col, value_col)
    comp = h3.compact_cells(list(cells))
    out = pd.DataFrame({cell_col: comp})
    out["res"] = out[cell_col].map(h3.get_resolution)
    return out
