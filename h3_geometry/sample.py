"""Synthetic example data generation.

Deterministic: ``sample_df(seed=11)`` reproduces exactly the known numbers
(cell counts, overlap, holes and fill) of the notebook. The shapes are organic
"globs" built at resolution 11 — smooth closed loops with variable thickness,
plus punched holes — localized around Valencia's city centre and surroundings,
instead of plain hexagon disks.
"""

import numpy as np
import pandas as pd

from .config import RES, VLC, CELL_COL, VALUE_COL

__all__ = ["blob", "streak", "frame", "sample_df"]


def _catmull_rom(pts, samples_per_seg=16):
    """Closed Catmull-Rom spline through *pts* -> smooth sample points."""
    n = len(pts)
    out = []
    for i in range(n):
        p0 = pts[i - 1]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for j in range(samples_per_seg):
            t = j / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return out


def _holes(cells, n_holes, r_hole, rng):
    """Punch *n_holes* CLOSED holes (each with a guard ring) into *cells*."""
    import h3

    punched = 0
    for c in rng.permutation(sorted(cells)):
        if punched >= n_holes:
            break
        r = int(rng.integers(*r_hole))
        hole = set(h3.grid_disk(c, r))
        # the hole + its guard ring must fit inside:
        if set(h3.grid_disk(c, r + 1)) <= cells:
            cells -= hole
            punched += 1
    return cells


def blob(center, n_ctrl=5, spread=0.006, r_disk=(5, 12), r_jitter=2.5,
         n_holes=6, r_hole=(1, 2), rng=None):
    """Organic closed "glob": disks of variable size along a smooth loop.

    A closed Catmull-Rom spline is drawn through random control points around
    *center* and disks of random radius are placed along it, so the result is
    a lumpy, lobed blob (amoeba-like) instead of a plain circle.
    """
    import h3

    rng = rng if rng is not None else np.random.default_rng()
    ctrl = [(center[0] + rng.normal(0, spread),
             center[1] + rng.normal(0, spread)) for _ in range(n_ctrl)]
    cells = set()
    for lat, lon in _catmull_rom(ctrl):
        r = int(rng.integers(*r_disk) + rng.normal(0, r_jitter))
        c = h3.latlng_to_cell(lat, lon, RES)
        cells |= set(h3.grid_disk(c, max(0, r)))
    return _holes(cells, n_holes, r_hole, rng)


def streak(center, n_ctrl=4, spread=0.007, r_head=(8, 14), r_tail=(1, 3),
           n_holes=4, r_hole=(1, 2), rng=None):
    """Elongated curvy shape: thick head that tapers into a thin tail.

    The same closed spline is sampled but the disk radius decays from *r_head*
    to *r_tail* along the path, producing a comet / banana-like shape.
    """
    import h3

    rng = rng if rng is not None else np.random.default_rng()
    ctrl = [(center[0] + rng.normal(0, spread),
             center[1] + rng.normal(0, spread)) for _ in range(n_ctrl)]
    path = _catmull_rom(ctrl)
    n = len(path)
    cells = set()
    for i, (lat, lon) in enumerate(path):
        f = 1.0 - i / n  # 1 at the head, 0 at the tail
        base = r_tail[0] + (r_head[1] - r_tail[0]) * f
        r = int(base + rng.normal(0, 1.5))
        c = h3.latlng_to_cell(lat, lon, RES)
        cells |= set(h3.grid_disk(c, max(0, r)))
    return _holes(cells, n_holes, r_hole, rng)


def frame(rng, carrier, cells, loc="Valencia"):
    """Builds a DataFrame shaped like ``iso2/carrier/kgi/h3cell/value``."""
    cells = sorted(cells)
    return pd.DataFrame({
        "iso2": "ES",
        "carrier": carrier,
        "kgi": [f"{k}+{loc}" for k in rng.choice(["KEY", "RB"], size=len(cells))],
        CELL_COL: cells,
        VALUE_COL: 1.0,
    })


def sample_df(seed=11, colt_center=VLC, tesa_center=None, loc="Valencia"):
    """Complete synthetic dataset: COLT (glob) and TESA (streak), same RNG
    as the notebook, both around Valencia's city centre and surroundings."""
    tesa_center = tesa_center or (colt_center[0] + 0.014, colt_center[1] + 0.020)
    rng = np.random.default_rng(seed)
    colt = blob(colt_center, rng=rng)
    tesa = streak(tesa_center, rng=rng)
    return pd.concat(
        [frame(rng, "COLT", colt, loc), frame(rng, "TESA", tesa, loc)],
        ignore_index=True,
    )
