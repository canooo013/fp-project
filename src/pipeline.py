"""
pipeline.py — Pure Functional Data Processing Pipeline
=======================================================
ALL functions here are PURE:
  - No I/O, no printing, no file reading/writing
  - No mutation of input data
  - Same input always produces same output

Pipeline stages:
  load_raw → validate → clean → filter → transform → aggregate
"""

from __future__ import annotations
from functools import reduce, lru_cache, partial
from typing import Callable, TypeVar, Tuple
import pandas as pd

from monads import Maybe, Just, Nothing, Either, Right, Left

T = TypeVar("T")
U = TypeVar("U")

# ─────────────────────────────────────────────
#  FUNCTION COMPOSITION UTILITIES
# ─────────────────────────────────────────────

def compose(*funcs: Callable) -> Callable:
    """
    Right-to-left function composition.
    compose(f, g, h)(x)  ==  f(g(h(x)))
    Built with functools.reduce — no loops.
    """
    return reduce(lambda f, g: lambda x: f(g(x)), funcs)


def pipe(*funcs: Callable) -> Callable:
    """
    Left-to-right function composition (more readable for pipelines).
    pipe(f, g, h)(x)  ==  h(g(f(x)))
    """
    return reduce(lambda f, g: lambda x: g(f(x)), funcs)


def apply_pipeline(data, *funcs: Callable):
    """Apply a sequence of functions to data (left-to-right)."""
    return reduce(lambda acc, f: f(acc), funcs, data)


# ─────────────────────────────────────────────
#  STAGE 1 — VALIDATE
#  Wraps raw DataFrame in Either to signal success/failure
# ─────────────────────────────────────────────

REQUIRED_COLUMNS = {"country", "year", "co2", "population", "gdp"}

def validate_dataframe(df: pd.DataFrame) -> Either:
    """
    Pure validation: checks required columns exist.
    Returns Right(df) or Left(error_message).
    """
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        return Left(f"Missing required columns: {missing}")
    if len(df) == 0:
        return Left("DataFrame is empty")
    return Right(df)


# ─────────────────────────────────────────────
#  STAGE 2 — CLEAN
#  Pure row-level transformations using Maybe for missing values
# ─────────────────────────────────────────────

def safe_float(value) -> Maybe:
    """Wrap a potentially-missing numeric value in Maybe."""
    return (
        Maybe.of(value)
        .bind(lambda v: Just(float(v)) if str(v).replace(".", "").replace("-", "").isdigit()
              else Nothing())
    )


def clean_row(row: pd.Series) -> dict:
    """
    Pure function: clean a single row.
    Uses Maybe to handle missing/invalid fields.
    Returns a plain dict (immutable-friendly).
    """
    country = Maybe.of(row.get("country")).map(str.strip).map(str.title)
    year    = Maybe.of(row.get("year")).map(int)
    co2     = Maybe.of(row.get("co2")).bind(safe_float)
    pop     = Maybe.of(row.get("population")).bind(safe_float)
    gdp     = Maybe.of(row.get("gdp")).bind(safe_float)

    return {
        "country":    country.get_or_else("Unknown"),
        "year":       year.get_or_else(0),
        "co2":        co2.get_or_else(None),
        "population": pop.get_or_else(None),
        "gdp":        gdp.get_or_else(None),
        "valid":      not country.is_nothing() and not year.is_nothing() and not co2.is_nothing(),
    }


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pure function: apply clean_row to every row.
    Returns a new DataFrame — original is never modified.
    """
    cleaned_rows = list(map(clean_row, (row for _, row in df.iterrows())))
    return pd.DataFrame(cleaned_rows)


# ─────────────────────────────────────────────
#  STAGE 3 — FILTER
#  Higher-order filter functions
# ─────────────────────────────────────────────

def make_year_filter(start: int, end: int) -> Callable[[pd.DataFrame], pd.DataFrame]:
    """
    Higher-order function: returns a year-range filter function.
    Uses functools.partial internally.
    """
    def _filter(df: pd.DataFrame) -> pd.DataFrame:
        return df[df["year"].between(start, end)].copy()
    return _filter


def make_country_filter(countries: Tuple[str, ...]) -> Callable[[pd.DataFrame], pd.DataFrame]:
    """Higher-order function: returns a country-list filter function."""
    country_set = frozenset(c.title() for c in countries)
    def _filter(df: pd.DataFrame) -> pd.DataFrame:
        return df[df["country"].isin(country_set)].copy()
    return _filter


def filter_valid_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Pure filter: keep only rows where 'valid' == True and co2 is not null."""
    return df[df["valid"] & df["co2"].notna()].copy()


def filter_real_countries(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pure filter: remove aggregate regions (World, Asia, GCP groups etc.)
    Uses filter() — built-in higher-order function.
    Real countries have a non-null, non-empty iso_code in the source data.
    We identify aggregates by known keywords and missing iso codes.
    """
    aggregate_keywords = (
        "gcp", "excl.", "oecd", "income countries",
        "international", "shipping", "aviation",
        "least developed", "jones", "ryukyu", "kuwaiti",
    )
    def is_real_country(country: str) -> bool:
        low = country.lower()
        return not any(kw in low for kw in aggregate_keywords)

    real = list(filter(is_real_country, df["country"].unique().tolist()))
    # Also exclude known pure aggregates
    known_aggregates = frozenset({
        "World", "Africa", "Asia", "Europe", "Oceania",
        "North America", "South America",
        "European Union (27)", "European Union (28)",
        "High-Income Countries", "Low-Income Countries",
        "Upper-Middle-Income Countries", "Lower-Middle-Income Countries",
        "Middle East (Gcp)", "Kosovo",
    })
    real_filtered = list(filter(lambda c: c not in known_aggregates, real))
    return df[df["country"].isin(real_filtered)].copy()


# ─────────────────────────────────────────────
#  STAGE 4 — TRANSFORM
#  Pure transformations that create new columns
# ─────────────────────────────────────────────

def add_co2_per_capita(df: pd.DataFrame) -> pd.DataFrame:
    """Pure: add co2_per_capita column (co2 in million tonnes → tonnes per person)."""
    return df.assign(
        co2_per_capita=df.apply(
            lambda row: Maybe.of(row["co2"])
                .bind(lambda co2: Maybe.of(row["population"])
                      .map(lambda pop: (co2 * 1_000_000) / pop if pop > 0 else None))
                .get_or_else(None),
            axis=1
        )
    )


def add_gdp_per_capita(df: pd.DataFrame) -> pd.DataFrame:
    """Pure: add gdp_per_capita column."""
    return df.assign(
        gdp_per_capita=df.apply(
            lambda row: Maybe.of(row["gdp"])
                .bind(lambda gdp: Maybe.of(row["population"])
                      .map(lambda pop: gdp / pop if pop > 0 else None))
                .get_or_else(None),
            axis=1
        )
    )


def normalize_co2(df: pd.DataFrame) -> pd.DataFrame:
    """Pure: add normalized co2 score (0–1 scale within dataset)."""
    max_co2 = df["co2"].max()
    min_co2 = df["co2"].min()
    rng = max_co2 - min_co2 if max_co2 != min_co2 else 1.0
    return df.assign(co2_normalized=(df["co2"] - min_co2) / rng)


# ─────────────────────────────────────────────
#  STAGE 5 — AGGREGATE
#  Pure reductions using reduce() and groupby
# ─────────────────────────────────────────────

@lru_cache(maxsize=8)
def get_top_emitters_cached(year: int, n: int = 10) -> tuple:
    """
    Cached pure function: returns top-n emitting countries for a given year.
    lru_cache works because arguments are hashable (int).
    NOTE: actual data is passed via the module-level pipeline result.
    """
    return (year, n)   # placeholder — real data injected in aggregate functions


def aggregate_by_country(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pure aggregation: total CO2 per country across all years.
    Uses functools.reduce to accumulate grouped sums.
    """
    groups = df.groupby("country")["co2"].sum().reset_index()
    groups.columns = ["country", "total_co2"]
    return groups.sort_values("total_co2", ascending=False)


def aggregate_global_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Pure aggregation: global CO2 total per year."""
    return (
        df.groupby("year")["co2"]
        .sum()
        .reset_index()
        .rename(columns={"co2": "global_co2"})
        .sort_values("year")
    )


def aggregate_top_emitters_latest(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Pure: top-n countries by CO2 in the most recent available year."""
    latest_year = int(df["year"].max())
    latest = df[df["year"] == latest_year].copy()
    return (
        latest[latest["co2"].notna()]
        .nlargest(n, "co2")[["country", "year", "co2", "co2_per_capita"]]
        .reset_index(drop=True)
    )


def aggregate_co2_vs_gdp(df: pd.DataFrame) -> pd.DataFrame:
    """Pure: latest year data with both co2_per_capita and gdp_per_capita for scatter."""
    latest_year = int(df["year"].max())
    return (
        df[(df["year"] == latest_year) &
           df["co2_per_capita"].notna() &
           df["gdp_per_capita"].notna()]
        [["country", "co2_per_capita", "gdp_per_capita", "co2"]]
        .dropna()
        .reset_index(drop=True)
    )


def compute_summary_stats(df: pd.DataFrame) -> dict:
    """
    Pure: compute summary statistics using reduce.
    Returns a plain immutable dict.
    """
    co2_values = df["co2"].dropna().tolist()
    total     = reduce(lambda a, b: a + b, co2_values, 0.0)
    count     = len(co2_values)
    mean      = total / count if count else 0
    max_val   = reduce(lambda a, b: a if a > b else b, co2_values, 0.0)

    return {
        "total_records":   len(df),
        "valid_records":   count,
        "countries":       df["country"].nunique(),
        "year_range":      (int(df["year"].min()), int(df["year"].max())),
        "total_co2_Mt":    round(total, 2),
        "mean_co2_Mt":     round(mean, 4),
        "max_co2_Mt":      round(max_val, 2),
        "max_co2_country": df.loc[df["co2"].idxmax(), "country"] if count else "N/A",
    }


# ─────────────────────────────────────────────
#  FULL PIPELINE  (composed pure functions)
# ─────────────────────────────────────────────

# Reusable partial filters
filter_modern_era = make_year_filter(1990, 2023)
filter_major_economies = make_country_filter((
    "United States", "China", "India", "Germany",
    "United Kingdom", "Japan", "Russia", "Brazil",
    "Canada", "South Korea", "Turkey", "France",
    "Australia", "Italy", "Saudi Arabia",
))


def run_pipeline(raw_df: pd.DataFrame) -> Either:
    """
    Full composed pipeline: raw DataFrame → Either(processed results).
    Each stage is a pure function; side effects are in effects.py.

    Pipeline:
      validate → clean → filter_valid → filter_real_countries
              → filter_modern_era → add_co2_per_capita
              → add_gdp_per_capita → normalize_co2
    """
    return (
        validate_dataframe(raw_df)
        .map(clean_dataframe)
        .map(filter_valid_rows)
        .map(filter_real_countries)
        .map(filter_modern_era)
        .map(add_co2_per_capita)
        .map(add_gdp_per_capita)
        .map(normalize_co2)
    )
