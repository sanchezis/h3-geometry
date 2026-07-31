"""Dataframe backend abstraction.

Today we work with pandas; the functions accept any dataframe (pandas,
geopandas, polars, pyspark) and normalize it internally with the ``to_pandas``
adapter from copernico. When another backend is needed, only the entry point
has to change, not the function signatures.
"""

from copernico._compat import to_pandas, detect_backend, Backend

__all__ = ["to_frame", "backend_of", "require_cols", "Backend"]


def to_frame(df):
    """Normalizes any supported dataframe to pandas.

    - pandas/geopandas  -> passthrough
    - polars             -> ``collect()`` + ``to_pandas()``
    - pyspark            -> ``toPandas()``
    """
    return to_pandas(df)


def backend_of(df):
    """Returns the detected ``Backend`` for *df* (pandas, polars, spark)."""
    return detect_backend(df)


def require_cols(df, cols):
    """Raises ``KeyError`` with a clear message if any column is missing."""
    df = to_frame(df)
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(
            f"Missing columns: {missing}. Present: {list(df.columns)}"
        )
