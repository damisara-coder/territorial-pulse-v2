"""Intégration des résultats du moteur d'analyse de la Personne 2 (outputs/analytics.json).

Deux familles de tests :
- format : un document au format du moteur, construit dans le test, toujours exécuté ;
- chaîne réelle : les livrables réels (Personne 1 + Personne 2) servis par l'API sont
  identiques aux fichiers produits ; exécuté dès que ces fichiers sont présents.
"""

from __future__ import annotations

import json

import pytest

from core.config import REAL_ANALYTICS_RESULTS_PATH, REAL_TERRITORIAL_DATA_PATH, REPO_ROOT, default_paths
from services.analytics_service import AnalyticsService, FileAnalyticsProvider
from services.api_service import ApiService
from services.data_service import DataService
from tests.conftest import FIXTURE_ANALYTICS, FIXTURE_TERRITORIAL, record


def engine_document(results, is_synthetic=False, latest_period="2024", dataset_version=None, **meta_overrides):
    """Document au format de analytics.pipeline.run (bloc `meta` + `territories` + blocs globaux)."""
    meta = {
        "generated_at": "2026-12-03T21:28:22+00:00",
        "latest_period": latest_period,
        "data_mode": "photographie annuelle (1 période)",
        "n_periods": 1,
        "is_synthetic": is_synthetic,
        "warning": "DONNÉES FICTIVES" if is_synthetic else None,
        "index_notice": "TPI partiel : 55% du poids de l'indice repose sur des données mesurées.",
        "capabilities": {"ranking": True, "trends": False},
        "data_quality": {"dataset_version": dataset_version} if dataset_version else None,
        **meta_overrides,
    }
    return {
        "meta": meta,
        "methodology": {"formula": "TPI = 0.30·E + 0.25·B", "weights": {"employment": 0.3, "business": 0.25}},
        "region_summary": {"regional_tpi": 51.5, "top": "A", "bottom": "B"},
        "territories": results,
        "ranking": [],
        "typology": {"groups": {}},
    }


def engine_result(tid, score, rank, interval=None, **extra):
    return {
        "territory_id": tid,
        "territory_name": f"Territoire {tid}",
        "pulse_score": score,
        "coverage": 0.55,
        "reliable": False,
        "rank": rank,
        "rank_interval": interval or [rank, rank],
        "scores": {"employment": score, "business": None, "web": None},
        "trend": {"direction": "stable", "variation": None, "variation_12m": None, "window": "3 mois"},
        "recommendations": [
            {
                "id": "r1",
                "title": "Titre",
                "priority": "high",
                "reason": "Raison",
                "actions": ["Action"],
                "evidence": {"pulse_score": score, "tpi_change_12m": None},
                "rule": "SI TPI < 35",
                "disclaimer": "Piste à étudier, pas une décision automatique.",
            }
        ],
        "narrative": "Synthèse.",
        "typology": "Profil",
        **extra,
    }


def api_for(write_json, document, territories=("A", "B", "C"), data_metadata=None):
    payload = {"metadata": data_metadata or {"is_mock": False},
               "territories": [record(t) for t in territories]}
    data = write_json("d.json", payload)
    results = write_json("analytics.json", document)
    return ApiService(DataService(data), AnalyticsService(FileAnalyticsProvider(results)))


# ---------------------------------------------------------------- format du moteur


@pytest.mark.parametrize(("synthetic", "nature"), [(False, "real"), (True, "mock")])
def test_engine_nature_follows_is_synthetic(write_json, synthetic, nature):
    api = api_for(write_json, engine_document(
        [engine_result("A", 80, 1)], is_synthetic=synthetic))
    status = api.analytics.status()
    assert status.nature == nature and status.is_mock is synthetic
    assert status.generated_at == "2026-12-03T21:28:22+00:00"


def test_engine_without_is_synthetic_is_undeclared(write_json):
    document = engine_document([engine_result("A", 80, 1)])
    del document["meta"]["is_synthetic"]
    assert api_for(write_json, document).analytics.status(
    ).nature == "undeclared"


def test_engine_fields_are_served_untouched(write_json):
    api = api_for(write_json, engine_document([engine_result("A", 80, 1)]))
    analytics = api.dashboard("A").model_dump(mode="json")["analytics"]
    expected = engine_result("A", 80, 1)
    for key in ("pulse_score", "scores", "trend", "recommendations", "coverage", "reliable", "rank", "rank_interval"):
        assert analytics[key] == expected[key], key
    assert analytics["recommendations"][0]["evidence"] == {
        "pulse_score": 80, "tpi_change_12m": None}
    # champ supplémentaire transmis tel quel
    assert analytics["territory_name"] == "Territoire A"


def test_ranking_uses_engine_rank_and_interval(write_json):
    # Le moteur classe B devant A malgré un score proche : son rang fait foi.
    results = [engine_result("A", 60.0, 2, [1, 3]), engine_result(
        "B", 59.9, 1, [1, 2]), engine_result("C", 10.0, 3)]
    api = api_for(write_json, engine_document(results))
    ranking = api.ranking()
    assert ranking.method == "analytics_rank"
    assert [(i.territory_id, i.position, i.rank_interval) for i in ranking.items] == [
        ("B", 1, [1, 2]),
        ("A", 2, [1, 3]),
        ("C", 3, [3, 3]),
    ]
    rank = api.dashboard("A").rank
    assert rank.position == 2 and rank.total == 3 and rank.method == "analytics_rank" and rank.rank_interval == [
        1, 3]


def test_ranking_falls_back_to_score_order_without_engine_rank(write_json):
    results = [engine_result("A", 60, 1), engine_result("B", 70, 2)]
    results[0]["rank"] = None
    ranking = api_for(write_json, engine_document(
        results), territories=("A", "B")).ranking()
    assert ranking.method == "pulse_score_order"
    assert [i.territory_id for i in ranking.items] == ["B", "A"]


def test_dev_fixture_keeps_score_order():
    api = ApiService(DataService(FIXTURE_TERRITORIAL), AnalyticsService(
        FileAnalyticsProvider(FIXTURE_ANALYTICS)))
    assert api.ranking().method == "pulse_score_order"
    assert api.analytics_summary().available is False


def test_engine_year_mismatch_hides_results_and_is_reported(write_json):
    api = api_for(write_json, engine_document(
        [engine_result("A", 80, 1)], latest_period="2023"))
    # données 2024, résultats 2023 : pas d'affichage croisé
    assert api.dashboard("A").analytics is None
    assert any("portent sur 2023" in issue for issue in api.health().issues)


def test_monthly_period_is_read_as_its_year(write_json):
    api = api_for(write_json, engine_document(
        [engine_result("A", 80, 1)], latest_period="2024-06"))
    assert api.dashboard("A").analytics is not None


def test_dataset_version_mismatch_is_reported(write_json):
    document = engine_document(
        [engine_result("A", 80, 1)], dataset_version="0.2.0")
    api = api_for(write_json, document, data_metadata={
                  "is_mock": False, "dataset_version": "0.3.0"})
    assert any(
        "version 0.2.0" in issue and "0.3.0" in issue for issue in api.health().issues)


def test_summary_passes_engine_blocks_through(write_json):
    document = engine_document([engine_result("A", 80, 1)])
    summary = api_for(write_json, document).analytics_summary()
    assert summary.available is True
    assert summary.engine_meta == document["meta"]
    assert summary.methodology == document["methodology"]
    assert summary.region_summary == document["region_summary"]
    assert summary.typology == document["typology"]
    assert summary.stress_test is None  # absent du document : jamais inventé
    assert summary.meta.period == "2024"


def test_default_paths():
    assert default_paths("dev") == (
        "backend/fixtures/dev_territorial_data.json",
        "backend/fixtures/dev_analytics_results.json",
    )
    assert default_paths("real") == (
        REAL_TERRITORIAL_DATA_PATH, REAL_ANALYTICS_RESULTS_PATH)
    both = all((REPO_ROOT / p).exists()
               for p in (REAL_TERRITORIAL_DATA_PATH, REAL_ANALYTICS_RESULTS_PATH))
    assert default_paths("auto") == (default_paths(
        "real") if both else default_paths("dev"))


# ---------------------------------------------------------------- chaîne réelle Personne 1 → Personne 2 → API

REAL_DATA = REPO_ROOT / REAL_TERRITORIAL_DATA_PATH
REAL_RESULTS = REPO_ROOT / REAL_ANALYTICS_RESULTS_PATH
needs_real = pytest.mark.skipif(
    not (REAL_DATA.exists() and REAL_RESULTS.exists()),
    reason="livrables réels absents (data/processed/ de la Personne 1 et outputs/ de la Personne 2)",
)


@pytest.fixture
def real_api() -> ApiService:
    return ApiService(DataService(REAL_DATA), AnalyticsService(FileAnalyticsProvider(REAL_RESULTS)))


@pytest.fixture
def engine_output() -> dict:
    return json.loads(REAL_RESULTS.read_text(encoding="utf-8"))


@needs_real
def test_real_chain_is_declared_real_and_consistent(real_api, engine_output):
    health = real_api.health()
    assert health.territorial_data.nature == "real" and health.analytics.nature == "real"
    assert engine_output["meta"]["is_synthetic"] is False
    assert health.issues == []


@needs_real
def test_real_results_are_served_exactly_as_produced(real_api, engine_output):
    for produced in engine_output["territories"]:
        served = real_api.dashboard(produced["territory_id"]).model_dump(
            mode="json")["analytics"]
        assert served == json.loads(json.dumps(
            produced)), produced["territory_id"]


@needs_real
def test_real_ranking_matches_engine_ranking(real_api, engine_output):
    ranking = real_api.ranking()
    assert ranking.method == "analytics_rank"
    served = [(i.position, i.territory_id, i.pulse_score, i.rank_interval)
              for i in ranking.items]
    produced = [(r["rank"], r["territory_id"], r["pulse_score"],
                 r["rank_interval"]) for r in engine_output["ranking"]]
    assert served == produced


@needs_real
def test_real_recommendations_match_engine(real_api, engine_output):
    for produced in engine_output["territories"]:
        served = real_api.recommendations(
            produced["territory_id"]).model_dump(mode="json")
        assert served["recommendations"] == produced["recommendations"]
        assert served["pulse_score"] == produced["pulse_score"]


@needs_real
def test_real_summary_matches_engine(real_api, engine_output):
    summary = real_api.analytics_summary().model_dump(mode="json")
    assert summary["engine_meta"] == engine_output["meta"]
    assert summary["methodology"] == engine_output["methodology"]
    assert summary["region_summary"] == engine_output["region_summary"]
    assert summary["stress_test"] == engine_output["stress_test"]


@needs_real
def test_real_vintages_are_preserved(real_api):
    dashboard = real_api.dashboard("TNG-01")
    # millésime antérieur, jamais présenté comme 2024
    assert dashboard.indicator_years["tourism_activity"] == 2024
    assert dashboard.territory.year == 2024


@needs_real
def test_real_stress_test_serves_every_field_the_crash_test_page_reads(real_api, engine_output):
    """La page Crash Test lit ces champs : ils doivent arriver intacts, scénario favorable compris."""
    stress = real_api.analytics_summary().model_dump(mode="json")[
        "stress_test"]
    for key in ("method", "headline", "measured_finding", "channels", "calibration", "exposure", "elasticities", "scenarios", "territories"):
        assert key in stress, key
    scenarios = stress["scenarios"]
    assert len(scenarios) == len(engine_output["stress_test"]["scenarios"])
    favourable = [s for s in scenarios.values() if s["positive"]]
    assert favourable, "le scénario favorable du moteur doit être transmis"
    assert all(row["delta"] >=
               0 for s in favourable for row in s["territories"])
    row_fields = {"territory_id", "tpi_before", "tpi_after", "delta",
                  "rank_before", "rank_after", "main_channel", "indicator_changes"}
    for scenario in scenarios.values():
        assert scenario["story"] and scenario["shocks"]
        for row in scenario["territories"]:
            assert row_fields <= set(row)
    for territory in stress["territories"].values():
        assert {"resilience", "profile", "mean_loss",
                "worst_scenario", "losses"} <= set(territory)
        assert territory["territory_name"] in stress["exposure"]
    for channel in stress["channels"]:
        assert {"label", "detail", "calibrate_with"} <= set(
            stress["channels"][channel])
        assert "status" in stress["calibration"][channel]
