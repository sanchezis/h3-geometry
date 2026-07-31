"""Tests for the backend adapter (pandas today; other backends optional)."""

import pandas as pd
import pytest

from copernico._compat import Backend

from h3_geometry.backend import backend_of, to_frame


def test_to_frame_pandas_passthrough(df):
    assert to_frame(df) is df


def test_detect_backend_pandas(df):
    assert backend_of(df) == Backend.PANDAS


def test_to_frame_rejects_unknown():
    with pytest.raises(TypeError):
        to_frame({"not": "a dataframe"})


@pytest.mark.backend
def test_geopandas_backend():
    pytest.importorskip("geopandas")
    import geopandas as gpd
    from shapely.geometry import Point
    g = gpd.GeoDataFrame({"geometry": [Point(0, 0)]})
    assert backend_of(g) == Backend.PANDAS
    assert isinstance(to_frame(g), pd.DataFrame)


@pytest.mark.backend
def test_polars_backend():
    pl = pytest.importorskip("polars")
    frame = pl.DataFrame({"iso2": ["ES"], "carrier": ["COLT"]})
    assert backend_of(frame) == Backend.POLARS
    out = to_frame(frame)
    assert isinstance(out, pd.DataFrame)
    assert out.carrier.iloc[0] == "COLT"
