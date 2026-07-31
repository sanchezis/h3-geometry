"""h3-geometry: H3 operations on DataFrames (backend-agnostic).

The H3 cells always live in the dataframe column; the functions receive
``(df, key)`` and filter by a ``value`` threshold (today ``>= 1.0``).
"""

__version__ = "0.1.0"

from .config import (
    RES, VLC, GROUP_COLS, CELL_COL, VALUE_COL, DEFAULT_MIN_VALUE,
    PALETTE, COLORS,
)
from .backend import to_frame, backend_of, require_cols, Backend
from .sample import blob, frame, sample_df
from .ops import (
    h3shape_to_polys, group_cells, key_counts, keys_of,
    overlap, dissolve_info, fill_holes, fill_report, compact,
)
from .polygons import (
    ring_to_xy, shape_to_multipolygon, group_to_polygons, to_shapefile,
)
from .plotting import feature, layer, plot_h3, plot_polygons, display_map

__all__ = [
    "RES", "VLC", "GROUP_COLS", "CELL_COL", "VALUE_COL", "DEFAULT_MIN_VALUE",
    "PALETTE", "COLORS",
    "to_frame", "backend_of", "require_cols", "Backend",
    "blob", "frame", "sample_df",
    "h3shape_to_polys", "group_cells", "key_counts", "keys_of",
    "overlap", "dissolve_info", "fill_holes", "fill_report", "compact",
    "ring_to_xy", "shape_to_multipolygon", "group_to_polygons", "to_shapefile",
    "feature", "layer", "plot_h3", "plot_polygons", "display_map",
]
