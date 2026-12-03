"""Transformations that make indicators comparable on a 0-100 scale.

Pipeline per indicator:  raw → 3-month smoothing (noisy counts) → per capita → log → seasonal adjustment
→ robust bounds (P2–P98 + 15 % margin) → min-max (fixed bounds) → direction (100 - x if unfavourable).

Bounds are computed once over the WHOLE panel (all territories, all months),
not per month: otherwise a province whose score stays at 60 could look
"stable" while the whole region collapsed. Fixed bounds make scores
comparable both across territories and through time, and let the simulator
re-score a hypothetical value consistently.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from analytics.core.indicators import INDICATORS


@dataclass
class Bounds:
    low: float
    high: float

    def to_dict(self) -> dict:
        return {"low": self.low, "high": self.high}


def is_monthly(df: pd.DataFrame) -> bool:
    return df["date"].dt.month.nunique() > 1


def seasonal_adjust(df: pd.DataFrame, col: str) -> pd.Series:
    """Remove each territory's average month-of-year effect (additive, on the
    already log-transformed series), keeping the territory's overall level."""
    month = df["date"].dt.month
    monthly_mean = df.groupby([df["territory_id"], month])[col].transform("mean")
    overall_mean = df.groupby("territory_id")[col].transform("mean")
    return df[col] - monthly_mean + overall_mean


def transform_indicator(df: pd.DataFrame, key: str) -> pd.Series:
    """Raw value → comparable value (before scaling)."""
    ind = INDICATORS[key]
    x = df[key].astype(float)
    if ind.smooth > 1 and is_monthly(df):  # small monthly counts are Poisson-noisy
        x = x.groupby(df["territory_id"]).transform(lambda s: s.rolling(ind.smooth, min_periods=2).mean().where(s.notna()))
    if ind.per_capita and "population" in df.columns:
        x = x / df["population"] * 10_000
    if ind.log:
        x = np.log1p(x.clip(lower=0))
    if ind.seasonal and is_monthly(df):
        x = seasonal_adjust(df.assign(_x=x), "_x")
    return x


def fit_bounds(x: pd.Series, q_low: float = 0.02, q_high: float = 0.98, margin: float = 0.15) -> Bounds:
    """Robust bounds: quantiles instead of min/max so one outlier does not
    compress every other territory into a narrow band, widened by a margin so
    the weakest/strongest territories are not stuck at 0/100 (otherwise the
    décrochage of an already-weak territory would be invisible)."""
    x = x.dropna()
    if x.empty:
        return Bounds(np.nan, np.nan)
    lo, hi = float(x.quantile(q_low)), float(x.quantile(q_high))
    pad = margin * (hi - lo)
    return Bounds(lo - pad, hi + pad)


def minmax_score(x: pd.Series | np.ndarray | float, bounds: Bounds, direction: int = 1):
    """Scale to 0-100 using fixed bounds; values outside are clipped.
    If low == high (no variation), every observed value gets a neutral 50.
    NaN stays NaN: a missing value is never replaced by a fake score."""
    if not np.isfinite(bounds.low) or not np.isfinite(bounds.high):
        return x * np.nan
    if bounds.high - bounds.low < 1e-12:
        score = x * 0 + 50.0
    else:
        score = (np.clip(x, bounds.low, bounds.high) - bounds.low) / (bounds.high - bounds.low) * 100
    return 100 - score if direction < 0 else score


def zscore(x: pd.Series) -> pd.Series:
    sd = x.std()
    return (x - x.mean()) / sd if sd and sd > 0 else x * 0
