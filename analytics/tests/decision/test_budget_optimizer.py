import pytest

from analytics.decision.budget_optimizer import (
    FastScorer,
    efficiency_equity_frontier,
    lever_changes,
    optimise_budget,
)
from analytics.decision.simulator import what_if
from analytics.pipeline.run import TOURISM_POTENTIAL


def test_fast_scorer_matches_simulator(nmodel):
    fs = FastScorer(nmodel)
    ch = {"tourist_nights": 0.2, "unemployment_rate": -0.1, "job_offers": 0.05}
    for tid in fs.ids:
        assert fs.tpi(tid, ch) == pytest.approx(what_if(nmodel, tid, ch)["tpi_after"], abs=0.06)


def test_lever_returns_are_decreasing():
    a = lever_changes({"training": 10}, 100_000, True)["job_offers"]
    b = lever_changes({"training": 20}, 100_000, True)["job_offers"]
    assert 0 < a < b < 2 * a


def test_tourism_lever_needs_potential():
    with_p = lever_changes({"tourism": 10}, 100_000, True)["tourist_nights"]
    without = lever_changes({"tourism": 10}, 100_000, False)["tourist_nights"]
    assert without == pytest.approx(0.3 * with_p)


def test_optimiser_spends_budget_and_beats_naive(nmodel, panel):
    r = optimise_budget(nmodel, panel, 300, 1.0, tourism_potential=TOURISM_POTENTIAL)
    assert sum(t["budget"] for t in r["territories"]) == pytest.approx(300)
    m = r["metrics"]
    assert m["optimised"]["objective"] > m["saupoudrage"]["objective"]
    assert m["optimised"]["objective"] > m["prorata_population"]["objective"]
    assert all(t["gain"] >= 0 for t in r["territories"])


def test_zero_budget(nmodel, panel):
    r = optimise_budget(nmodel, panel, 0)
    assert all(t["budget"] == 0 and t["gain"] == 0 for t in r["territories"])


def test_equity_shifts_money_to_lagging_provinces(nmodel, panel):
    share = lambda r: next(t["budget"] for t in r["territories"] if t["territory_id"] == "TTA-08")
    low = optimise_budget(nmodel, panel, 300, 0.0)
    high = optimise_budget(nmodel, panel, 300, 3.0)
    assert share(high) > share(low)
    assert high["metrics"]["optimised"]["spread_change"] < low["metrics"]["optimised"]["spread_change"]


def test_frontier_shows_tradeoff(nmodel, panel):
    f = efficiency_equity_frontier(nmodel, panel, 300, equities=(0, 3))
    a, b = f["points"]
    assert a["mean_gain"] >= b["mean_gain"] and a["spread_change"] >= b["spread_change"]
