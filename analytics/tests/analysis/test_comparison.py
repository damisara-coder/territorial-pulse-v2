import pytest

from analytics.analysis.comparison import compare, lead_lag, ranking, trend


def test_ranking_and_gap(model):
    r = ranking(model)
    assert r["rank"].tolist() == sorted(r["rank"].tolist())
    assert r["gap_to_regional_mean"].sum() == pytest.approx(0, abs=1e-6)


def test_compare_contributions_sum_to_gap(model):
    c = compare(model, "TTA-01", "TTA-08")
    assert sum(c["contributions"].values()) == pytest.approx(c["gap"], abs=0.1)
    assert c["main_driver"] in c["contributions"]


def test_trend_directions(model):
    assert trend(model, "TTA-08")["variation_12m"] < 0


def test_alternative_signals_lead_official(panel):
    ll = lead_lag(panel)
    assert ll and all(r["correlation_at_best_lag"] > 0.5 for r in ll)
    assert max(r["best_lag_months"] for r in ll) >= 1
