# h3-geometry

H3 operations on DataFrames (backend-agnostic: today pandas; geopandas, polars and pyspark available in the future).

## Installation

```bash
poetry install   # installs the package and dependencies
```

## Usage

The full workflow lives in `notebooks/valencia_colt_tesa_holes.ipynb`, which imports the `h3_geometry` package. Summary:

```python
from h3_geometry import sample_df, key_counts, overlap, fill_holes, compact, group_to_polygons

df = sample_df(seed=11)                       # synthetic data (COLT vs TESA)

counts = key_counts(df, group_cols=["carrier"])          # group + filter value >= 1
ovl = overlap(df, ("COLT",), ("TESA",), group_cols=["carrier"])

df_filled = fill_holes(df, ("COLT",), group_cols=["carrier"])   # fills holes (patch=True)
comp      = compact(df_filled, ("COLT",), group_cols=["carrier"])

poly = group_to_polygons(df_filled)           # 1 row per group with MultiPolygon geometry (lon, lat)
```

## Tests

```bash
poetry run pytest tests/ -q          # unit + integration
poetry run pytest tests/ -q -m integration
```

- `tests/test_unit_*.py` — unit tests for grouping, overlap, holes, fill, compaction, polygons and visuals.
- `tests/test_integration.py` — reproduces the exact notebook numbers with `seed=11`.
- `tests/test_backend.py` — verifies the backend adapter (pandas today; geopandas/polars/pyspark added with `pytest.importorskip`).
