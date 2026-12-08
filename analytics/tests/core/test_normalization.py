import numpy as np
import pandas as pd

from analytics.core.normalization import (
    Bounds,
    fit_bounds,
    minmax_score,
    transform_indicator,
)


def test_minmax_scales_and_clips():
    b = Bounds(0, 10)
    out = minmax_score(pd.Series([-5, 0, 5, 10, 20]), b)
    assert out.tolist() == [0, 0, 50, 100, 100]


def test_negative_direction_is_inverted():
    b = Bounds(5, 15)
    assert minmax_score(5.0, b, direction=-1) == 100
    assert minmax_score(15.0, b, direction=-1) == 0


def test_constant_indicator_gets_neutral_score():
    b = fit_bounds(pd.Series([3.0, 3.0, 3.0]))
    assert minmax_score(pd.Series([3.0, 3.0]), b).tolist() == [50, 50]


def test_missing_values_stay_missing():
    out = minmax_score(pd.Series([1.0, np.nan]), Bounds(0, 2))
    assert out.iloc[0] == 50 and np.isnan(out.iloc[1])


def test_all_missing_gives_nan_bounds():
    b = fit_bounds(pd.Series([np.nan, np.nan]))
    assert np.isnan(minmax_score(pd.Series([1.0]), b)).all()


def test_bounds_are_robust_to_outlier():
    x = pd.Series(list(range(100)) + [10_000])
    b = fit_bounds(x)
    assert b.high < 200  # a single outlier does not stretch the scale


def test_seasonal_adjustment_removes_month_effect(panel):
    x = transform_indicator(panel, "tourist_nights")
    by_month = x.groupby(panel["date"].dt.month).mean()
    raw = np.log1p(panel["tourist_nights"] / panel["population"] * 10_000)
    raw_by_month = raw.groupby(panel["date"].dt.month).mean()
    assert by_month.std() < raw_by_month.std() / 5
