"""The engine on P1's real deliverable (one-year snapshot, 2024): what runs, what is refused, and why."""
import json
from pathlib import Path

import pytest

from analytics.core.loader import load_panel, source_info
from analytics.decision.crash_test import exposure_from_p1
from analytics.pipeline.run import _json_default, run

DATA = Path(__file__).resolve().parents[3] / "data" / "processed"
pytestmark = pytest.mark.skipif(not (DATA / "territorial_data.csv").exists(), reason="données de P1 absentes")


@pytest.fixture(scope="module")
def real():
    panel, warnings = load_panel(DATA / "territorial_data.csv")
    exposure, calibration = exposure_from_p1(DATA / "exposure_data.csv")
    quality = json.loads((DATA / "data_quality_report.json").read_text(encoding="utf-8"))
    return panel, run(panel, warnings, None, exposure, calibration, quality)


def test_csv_and_json_deliverables_load_identically():
    a, _ = load_panel(DATA / "territorial_data.csv")
    b, _ = load_panel(DATA / "territorial_data.json")
    cols = ["territory_id", "unemployment_rate", "population", "establishment_count", "tourist_nights"]
    assert a[cols].equals(b[cols])
    assert not a["is_synthetic"].any()


def test_sources_and_vintages_are_kept(real):
    panel, _ = real
    info = source_info(panel)
    assert info["unemployment_rate"]["sources"] == ["HCP-RGPH-2024-ACT"]
    assert info["tourist_nights"]["years"] == [2019]  # older vintage must be displayed


def test_partial_indicator_is_excluded_not_compared(real):
    _, res = real
    assert "tourist_nights" in res["meta"]["excluded_indicators"]  # 1/8 territories
    assert "night_lights" in res["meta"]["missing_indicators"]
    assert all(t["scores"]["tourism"] is None for t in res["territories"])
    assert res["meta"]["index_notice"].startswith("TPI partiel")


def test_time_based_features_are_refused_with_a_reason(real):
    _, res = real
    cap = res["meta"]["capabilities"]
    assert not cap["nowcast"] and not cap["alerts"] and not cap["trends"]
    assert "Séries trop courtes" in res["meta"]["nowcast_unavailable_reason"]
    assert res["validation"]["alerts_backtest"]["available"] is False
    assert {a["name"] for a in res["ai_pipeline"] if not a["available"]} >= {"Nowcast du chômage"}


def test_ranking_extremes_are_robust(real):
    _, res = real
    rk = res["ranking"]
    assert rk[0]["territory_name"] == "Tanger-Assilah" and rk[0]["rank_interval"] == [1, 1]
    assert rk[-1]["territory_name"] == "Ouezzane" and rk[-1]["rank_interval"] == [8, 8]


def test_measured_exposure_replaces_hypothesis(real):
    _, res = real
    st = res["stress_test"]
    assert st["exposure"]["Fahs-Anjra"]["eu_demand"] == pytest.approx(0.851)
    assert st["calibration"]["eu_demand"]["status"].startswith("mesuré")
    assert st["calibration"]["border"]["status"] == "hypothèse"
    assert "Fahs-Anjra" in st["measured_finding"]


def test_typology_names_profiles(real):
    _, res = real
    groups = {g["label"]: set(g["territories"]) for g in res["typology"]["groups"]}
    assert groups["Emploi solide, peu d'entreprises"] == {"Fahs-Anjra", "Chefchaouen"}


def test_output_is_strict_json(real):
    _, res = real
    json.dumps(res, default=_json_default, allow_nan=False)
