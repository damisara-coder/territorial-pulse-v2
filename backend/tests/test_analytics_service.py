from __future__ import annotations

import pytest

from core.errors import InvalidDataFileError
from services.analytics_service import AnalyticsService, FileAnalyticsProvider
from tests.conftest import FIXTURE_ANALYTICS


def result(tid: str = "A", **overrides):
    base = {"territory_id": tid, "pulse_score": 50, "scores": {}, "trend": None, "recommendations": []}
    base.update(overrides)
    return base


def test_fixture_results_are_served_untouched():
    service = AnalyticsService(FileAnalyticsProvider(FIXTURE_ANALYTICS))
    res = service.result_for("TNG-01")
    assert res is not None
    assert res.pulse_score == 81
    assert res.trend.direction == "improving"
    assert res.recommendations[0].priority == "medium"


def test_unknown_territory_returns_none():
    service = AnalyticsService(FileAnalyticsProvider(FIXTURE_ANALYTICS))
    assert service.result_for("XXX-99") is None


def test_missing_analytics_degrades_gracefully(tmp_path):
    service = AnalyticsService(FileAnalyticsProvider(tmp_path / "absent.json"))
    assert service.result_for("TNG-01") is None
    assert service.status().available is False


def test_out_of_range_score_is_rejected(write_json):
    path = write_json("a.json", {"results": [result(pulse_score=140)]})
    with pytest.raises(InvalidDataFileError):
        FileAnalyticsProvider(path).results()


def test_duplicate_territory_is_rejected(write_json):
    path = write_json("a.json", {"results": [result("A"), result("A")]})
    with pytest.raises(InvalidDataFileError):
        FileAnalyticsProvider(path).results()


def test_fields_not_yet_in_contract_pass_through_unchanged(write_json):
    """Si la Personne 2 ajoute « signal » ou « evidence », ils sont transmis tels quels."""
    rec = {"title": "T", "priority": "high", "reason": "R", "actions": [], "signal": "S", "evidence": ["x"]}
    path = write_json("a.json", {"results": [result(recommendations=[rec])]})
    dumped = FileAnalyticsProvider(path).results()["A"].model_dump()
    assert dumped["recommendations"][0]["signal"] == "S"
    assert dumped["recommendations"][0]["evidence"] == ["x"]


def test_null_scores_are_kept(write_json):
    path = write_json("a.json", {"results": [result(pulse_score=None, scores={"employment": None})]})
    res = FileAnalyticsProvider(path).results()["A"]
    assert res.pulse_score is None and res.scores == {"employment": None}
