"""Les fixtures de développement respectent les contrats et sont bien marquées fictives."""

from __future__ import annotations

import json

from services.analytics_service import FileAnalyticsProvider
from services.data_service import DataService
from tests.conftest import FIXTURE_ANALYTICS, FIXTURE_TERRITORIAL


def test_territorial_fixture_validates_and_is_flagged_as_dev_fixture():
    service = DataService(FIXTURE_TERRITORIAL)
    loaded = service.loaded()
    assert loaded.metadata.is_mock is True
    assert loaded.nature == "dev_fixture"
    assert "FICTIVES" in (loaded.metadata.warning or "")
    assert len(loaded.content.by_territory) == 8
    assert loaded.content.years == [2023, 2024]


def test_territorial_fixture_sources_never_claim_a_real_source():
    payload = json.loads(FIXTURE_TERRITORIAL.read_text(encoding="utf-8"))
    for rec in payload["territories"]:
        for key, value in rec["indicators"].items():
            source = rec["sources"].get(key)
            if value is None:
                assert source is None, f"{rec['territory_id']}/{key} : valeur manquante mais source renseignée"
            else:
                assert source == "MOCK", f"{rec['territory_id']}/{key} : source non fictive"


def test_territorial_fixture_contains_missing_values_on_purpose():
    payload = json.loads(FIXTURE_TERRITORIAL.read_text(encoding="utf-8"))
    nulls = [r for r in payload["territories"] if None in r["indicators"].values()]
    assert nulls, "Les fixtures doivent contenir des null pour tester les états « donnée indisponible »"


def test_analytics_fixture_validates_and_covers_every_territory():
    provider = FileAnalyticsProvider(FIXTURE_ANALYTICS)
    loaded = provider.loaded()
    assert loaded.metadata.is_mock is True
    assert loaded.nature == "dev_fixture"
    territory_ids = set(DataService(FIXTURE_TERRITORIAL).dataset().by_territory)
    assert set(loaded.content) == territory_ids


def test_analytics_fixture_uses_only_contract_b_fields():
    """Les extensions proposées (signal, evidence, year) ne sont PAS utilisées tant qu'elles ne sont pas validées."""
    payload = json.loads(FIXTURE_ANALYTICS.read_text(encoding="utf-8"))
    for result in payload["results"]:
        assert set(result) == {"territory_id", "pulse_score", "scores", "trend", "recommendations"}
        for rec in result["recommendations"]:
            assert set(rec) == {"title", "priority", "reason", "actions"}
