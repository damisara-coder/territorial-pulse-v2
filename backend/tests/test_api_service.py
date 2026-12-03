"""Tests de l'assemblage des réponses (sans serveur HTTP)."""

from __future__ import annotations

import pytest

from core.errors import InvalidParameterError, TerritoryNotFoundError, YearNotAvailableError
from services.analytics_service import AnalyticsService, FileAnalyticsProvider
from services.api_service import ApiService
from services.data_service import DataService
from tests.conftest import FIXTURE_ANALYTICS, FIXTURE_TERRITORIAL, record


def make_service(data_path=FIXTURE_TERRITORIAL, analytics_path=FIXTURE_ANALYTICS) -> ApiService:
    return ApiService(DataService(data_path), AnalyticsService(FileAnalyticsProvider(analytics_path)))


def analytics_result(tid, score, **extra):
    return {"territory_id": tid, "pulse_score": score, "scores": {}, "trend": None, "recommendations": [], **extra}


@pytest.fixture
def api() -> ApiService:
    return make_service()


# ---------------------------------------------------------------- meta


def test_meta_reports_dev_fixture_nature(api):
    meta = api.dashboard("TNG-01").meta
    assert meta.territorial_data.nature == "dev_fixture"
    assert meta.analytics.nature == "dev_fixture"
    assert meta.period == "2024" and meta.panel_size == 8


# ---------------------------------------------------------------- health


def test_health_ok_with_fixtures(api):
    health = api.health()
    assert health.status == "ok" and health.issues == []


def test_health_degraded_when_analytics_missing(tmp_path):
    health = make_service(analytics_path=tmp_path / "absent.json").health()
    assert health.status == "degraded"
    assert health.analytics.available is False
    assert any("Analytics indisponibles" in issue for issue in health.issues)


def test_health_reports_id_mismatches(write_json):
    data = write_json("d.json", {"metadata": {"is_mock": True}, "territories": [record("A"), record("B")]})
    results = [analytics_result("A", 50), analytics_result("Z", 10)]
    res = write_json("r.json", {"metadata": {"is_mock": True}, "results": results})
    issues = make_service(data, res).health().issues
    assert any("Z" in i and "absents des données" in i for i in issues)
    assert any("B" in i and "sans résultat" in i for i in issues)


def test_health_flags_undeclared_nature(write_json):
    data = write_json("d.json", {"territories": [record("A")]})
    res = write_json("r.json", {"metadata": {"is_mock": True}, "results": [analytics_result("A", 50)]})
    assert any("is_mock" in i for i in make_service(data, res).health().issues)


# ---------------------------------------------------------------- regions / territories


def test_regions_and_territories(api):
    regions = api.regions()
    assert regions.items[0].territory_count == 8
    assert regions.meta.period == "2023–2024"
    territories = api.territories(year=2023)
    assert len(territories.items) == 8 and territories.meta.period == "2023"


# ---------------------------------------------------------------- dashboard


def test_dashboard_serves_data_and_analytics_untouched(api):
    dash = api.dashboard("TNG-01")
    assert dash.territory.year == 2024
    assert dash.indicators == DataService(FIXTURE_TERRITORIAL).record("TNG-01").indicators
    assert dash.analytics.pulse_score == 81
    assert dash.rank.position == 1 and dash.rank.total == 8
    assert dash.rank.method == "pulse_score_order"


def test_dashboard_previous_year_has_no_analytics(api):
    dash = api.dashboard("TNG-01", 2023)
    assert dash.territory.year == 2023
    assert dash.analytics is None and dash.rank is None
    assert dash.indicators["population"] is not None


def test_dashboard_errors(api):
    with pytest.raises(TerritoryNotFoundError):
        api.dashboard("XXX-99")
    with pytest.raises(YearNotAvailableError):
        api.dashboard("TNG-01", 1999)


def test_dashboard_without_analytics_still_returns_indicators(tmp_path):
    dash = make_service(analytics_path=tmp_path / "absent.json").dashboard("TNG-01")
    assert dash.analytics is None and dash.rank is None
    assert dash.indicators["population"] is not None
    assert dash.meta.analytics.available is False


# ---------------------------------------------------------------- indicators


def test_indicators_history(api):
    res = api.indicators("TNG-06")
    assert [r.year for r in res.history] == [2023, 2024]
    assert res.history[1].indicators["unemployment_rate"] is None  # jamais comblé avec 2023
    assert res.territory.year is None


# ---------------------------------------------------------------- ranking


def test_ranking_is_sorted_by_provided_score(api):
    ranking = api.ranking()
    scores = [i.pulse_score for i in ranking.items]
    assert scores == sorted(scores, reverse=True)
    assert ranking.items[0].territory_id == "TNG-01"
    assert ranking.total == 8 and ranking.year == 2024


def test_ranking_limit_keeps_total(api):
    ranking = api.ranking(limit=3)
    assert len(ranking.items) == 3 and ranking.total == 8


def test_ranking_ties_share_position_and_unscored_are_unranked(write_json):
    data = write_json("d.json", {"territories": [record(t) for t in "ABCD"]})
    res = write_json(
        "r.json",
        {"results": [analytics_result(t, s) for t, s in (("A", 70), ("B", 70), ("C", 40), ("D", None))]},
    )
    ranking = make_service(data, res).ranking()
    assert [(i.territory_id, i.position) for i in ranking.items] == [("A", 1), ("B", 1), ("C", 3)]
    assert [t.territory_id for t in ranking.unranked] == ["D"]


def test_ranking_for_year_without_analytics_ranks_nobody(api):
    ranking = api.ranking(year=2023)
    assert ranking.items == [] and len(ranking.unranked) == 8


def test_ranking_region_filter(api):
    assert api.ranking(region="Région inexistante").total == 0


# ---------------------------------------------------------------- compare


def test_compare_two_territories(api):
    res = api.compare("TNG-01, TNG-03")
    assert [t.territory.territory_id for t in res.territories] == ["TNG-01", "TNG-03"]
    assert res.territories[1].analytics.pulse_score == 52


@pytest.mark.parametrize("ids", ["TNG-01", "TNG-01,TNG-01", ",".join(f"TNG-0{i}" for i in range(1, 7)), " , "])
def test_compare_invalid_ids(api, ids):
    with pytest.raises(InvalidParameterError):
        api.compare(ids)


def test_compare_unknown_ids_are_listed(api):
    with pytest.raises(TerritoryNotFoundError) as exc:
        api.compare("TNG-01,XXX-98,XXX-99")
    assert exc.value.details["unknown_ids"] == ["XXX-98", "XXX-99"]


def test_compare_year_missing_for_one_territory(write_json):
    data = write_json("d.json", {"territories": [record("A", 2024), record("B", 2023)]})
    with pytest.raises(YearNotAvailableError) as exc:
        make_service(data).compare("A,B", 2024)
    assert exc.value.details["territory_ids"] == ["B"]


# ---------------------------------------------------------------- recommendations


def test_recommendations_for_territory(api):
    res = api.recommendations("TNG-05")
    assert res.pulse_score == 41 and len(res.recommendations) == 2


def test_recommendations_without_analytics(tmp_path):
    res = make_service(analytics_path=tmp_path / "absent.json").recommendations("TNG-05")
    assert res.pulse_score is None and res.recommendations == []


def test_recommendations_list_filters(api):
    all_items = api.recommendations_list()
    assert len(all_items.items) == 8
    high = api.recommendations_list(priority="high")
    assert high.items and all(r.priority == "high" for item in high.items for r in item.recommendations)
    assert api.recommendations_list(priority="inconnue").items == []
