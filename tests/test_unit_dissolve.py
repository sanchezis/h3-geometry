"""Unit tests for dissolve to polygon and hole detection."""

import pytest

import h3

from h3_geometry.config import RES
from h3_geometry.sample import frame
from h3_geometry.ops import dissolve_info


def test_dissolve_single_component_no_holes():
    """A compact disk -> 1 component, 0 holes (single LatLngPoly path)."""
    rng = __import__("numpy").random.default_rng(0)
    c = h3.latlng_to_cell(39.4699, -0.3763, RES)
    data = frame(rng, "COLT", set(h3.grid_disk(c, 3)))
    polys = dissolve_info(data, ("COLT",), group_cols=["carrier"])
    assert len(polys) == 1
    assert len(polys[0].holes) == 0


def test_dissolve_multi_component():
    """Two separate disks -> several components (LatLngMultiPoly path)."""
    import numpy as np
    rng = np.random.default_rng(0)
    c1 = h3.latlng_to_cell(39.4699, -0.3763, RES)
    c2 = h3.latlng_to_cell(39.4699, -0.25, RES)
    cells = set(h3.grid_disk(c1, 2)) | set(h3.grid_disk(c2, 2))
    data = frame(rng, "COLT", cells)
    polys = dissolve_info(data, ("COLT",), group_cols=["carrier"])
    assert len(polys) >= 2


def test_dissolve_punched_disk_has_one_hole(punched):
    data, cells, hole = punched
    polys = dissolve_info(data, ("COLT",), group_cols=["carrier"])
    assert len(polys) == 1
    assert len(polys[0].holes) == 1
