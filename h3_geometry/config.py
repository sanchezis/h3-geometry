"""Global configuration for the h3-geometry project.

All analysis is grouped by ``iso2 + carrier + kgi`` and filters cells by a
``value`` threshold (today ``>= 1.0``; in the future ``>= 0.5``).
"""

RES = 11
VLC = (39.4699, -0.3763)

GROUP_COLS = ["iso2", "carrier", "kgi"]
CELL_COL = "h3cell"
VALUE_COL = "value"
DEFAULT_MIN_VALUE = 1.0

PALETTE = [
    "#e41a1c", "#377eb8", "#4daf4a", "#984ea3",
    "#ff7f00", "#a65628", "#f781bf", "#999999",
]
COLORS = {"COLT": "#e41a1c", "TESA": "#377eb8"}
