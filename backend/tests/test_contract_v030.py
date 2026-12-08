"""Alignement sur le contrat de données v0.3.0 de la Personne 1 (docs/api_contract.md).

Couvre : clé `territories`, `admin_code`, `indicator_years`, table de référence des
territoires, valeurs manquantes, millésimes, et absence de toute modification des données.
"""

from __future__ import annotations

import json

import pytest

from core.errors import InvalidDataFileError
from services.analytics_service import AnalyticsService, FileAnalyticsProvider
from services.api_service import ApiService
from services.data_checks import check_records
from services.data_service import DataService
from tests.conftest import FIXTURE_ANALYTICS, FIXTURE_TERRITORIAL, record

REFERENCE_TABLE = {  # contrat §1.1
    "TNG-01": "Tanger-Assilah",
    "TNG-02": "M'diq-Fnideq",
    "TNG-03": "Tétouan",
    "TNG-04": "Fahs-Anjra",
    "TNG-05": "Larache",
    "TNG-06": "Ouezzane",
    "TNG-07": "Chefchaouen",
    "TNG-08": "Al Hoceïma",
}
REGION = "Tanger-Tétouan-Al Hoceïma"
CONTRACT_FIELDS = (
    "territory_id", "region", "territory_name", "admin_code", "year", "indicators", "sources", "indicator_years"
)


def api(data_path=FIXTURE_TERRITORIAL, analytics_path=FIXTURE_ANALYTICS) -> ApiService:
    return ApiService(DataService(data_path), AnalyticsService(FileAnalyticsProvider(analytics_path)))


# ---------------------------------------------------------------- fixtures alignées


def test_fixture_follows_reference_table_and_region_spelling():
    payload = json.loads(FIXTURE_TERRITORIAL.read_text(encoding="utf-8"))
    assert "territories" in payload and "records" not in payload
    names = {r["territory_id"]: r["territory_name"] for r in payload["territories"]}
    assert names == REFERENCE_TABLE
    assert {r["region"] for r in payload["territories"]} == {REGION}
    assert payload["metadata"]["contract_version"] == "0.3.0"
    assert payload["metadata"]["is_mock"] is True


def test_fixture_respects_serialization_rules():
    """Contrat §3.2 : mêmes clés dans les trois blocs ; null partout si non mesuré."""
    payload = json.loads(FIXTURE_TERRITORIAL.read_text(encoding="utf-8"))
    for rec in payload["territories"]:
        assert rec["admin_code"] is None
        assert list(rec["indicators"]) == list(rec["sources"]) == list(rec["indicator_years"])
        for key, value in rec["indicators"].items():
            if value is None:
                assert rec["sources"][key] is None and rec["indicator_years"][key] is None
            else:
                assert rec["sources"][key] == "MOCK" and rec["indicator_years"][key] is not None


def test_fixture_contains_an_older_vintage_on_purpose():
    rec = DataService(FIXTURE_TERRITORIAL).record("TNG-02", 2024)
    assert rec.indicator_years["tourism_activity"] == 2023
    assert check_records([rec]) == []  # millésime antérieur : légitime, pas une erreur


def test_old_records_key_is_rejected_with_explanation(write_json):
    path = write_json("old.json", {"metadata": {}, "records": [record()]})
    with pytest.raises(InvalidDataFileError) as exc:
        DataService(path).dataset()
    assert exc.value.details["found"] == ["metadata", "records"]


# ---------------------------------------------------------------- réponses de l'API


def test_dashboard_exposes_admin_code_and_indicator_years():
    dash = api().dashboard("TNG-02")
    assert dash.territory.admin_code is None
    assert dash.indicator_years["tourism_activity"] == 2023
    assert dash.indicator_years["population"] == 2024
    assert set(dash.indicator_years) == set(dash.indicators)


def test_years_follow_their_own_indicator():
    """Chaque année reste associée à son indicateur, jamais à un autre."""
    dash = api().dashboard("TNG-04")
    for key, value in dash.indicators.items():
        assert (value is None) == (dash.indicator_years[key] is None), key


def test_compare_exposes_indicator_years():
    res = api().compare("TNG-01,TNG-02")
    by_id = {t.territory.territory_id: t for t in res.territories}
    assert by_id["TNG-02"].indicator_years["tourism_activity"] == 2023
    assert by_id["TNG-01"].indicator_years["tourism_activity"] == 2024


def test_history_records_carry_their_own_years():
    history = api().indicators("TNG-02").history
    assert [r.indicator_years["tourism_activity"] for r in history] == [2023, 2023]
    assert [r.year for r in history] == [2023, 2024]


def test_integers_are_served_unchanged():
    dumped = api().dashboard("TNG-01").model_dump(mode="json")
    assert dumped["indicators"]["population"] == 1068000
    assert isinstance(dumped["indicators"]["population"], int)
    assert isinstance(dumped["indicators"]["unemployment_rate"], float)


def test_file_without_indicator_years_is_still_readable(write_json):
    """Compatibilité : millésimes absents → réponse vide (millésime inconnu) + alerte, sans rejet."""
    legacy = record("A")
    del legacy["indicator_years"], legacy["admin_code"]
    path = write_json("legacy.json", {"metadata": {"is_mock": True}, "territories": [legacy, record("B")]})
    service = api(data_path=path)
    dash = service.dashboard("A")
    assert dash.indicator_years == {} and dash.territory.admin_code is None
    assert any("Millésimes absents" in issue and "A/2024" in issue for issue in service.health().issues)


def test_fixtures_raise_no_consistency_issue():
    assert api().health().issues == []


# ---------------------------------------------------------------- contrôles de cohérence


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"indicator_years": {"population": 2024}}, "Clés différentes"),
        ({"sources": {"population": "MOCK", "unemployment_rate": "HCP"}}, "règle 4"),
        ({"indicator_years": {"population": 2024, "unemployment_rate": 2024}}, "règle 4"),
        ({"indicator_years": {"population": None, "unemployment_rate": None}}, "Valeur mesurée sans année"),
        ({"indicator_years": {"population": 2025, "unemployment_rate": None}}, "après l'année de référence"),
    ],
)
def test_consistency_checks_report_without_rejecting(write_json, overrides, expected):
    path = write_json("c.json", {"territories": [record(**overrides)]})
    service = DataService(path)
    issues = check_records(service.dataset().by_territory["T-01"])
    assert any(expected in issue for issue in issues), issues
    assert service.record("T-01").indicators["population"] == 1000  # donnée intacte


# ---------------------------------------------------------------- fichiers réels de la Personne 1


@pytest.mark.parametrize(
    ("relative_path", "expected_nature"),
    [("data/processed/territorial_data.json", "real"), ("data/mock/territorial_data.json", "mock")],
)
def test_person_1_files_are_read_unchanged(relative_path, expected_nature):
    """S'exécute dès que les livrables de la Personne 1 sont présents dans le dépôt."""
    from core.config import REPO_ROOT

    path = REPO_ROOT / relative_path
    if not path.exists():
        pytest.skip(f"{relative_path} absent de cette branche")
    raw = json.loads(path.read_text(encoding="utf-8"))
    service = DataService(path)
    assert service.status().nature == expected_nature
    assert set(service.dataset().by_territory) == set(REFERENCE_TABLE)
    for raw_record in raw["territories"]:
        served = service.record(raw_record["territory_id"], raw_record["year"]).model_dump(mode="json")
        for field in CONTRACT_FIELDS:
            assert served[field] == raw_record[field], (raw_record["territory_id"], field)
            assert json.dumps(served[field]) == json.dumps(raw_record[field])  # mêmes types (int/float)
    assert check_records([r for h in service.dataset().by_territory.values() for r in h]) == []
