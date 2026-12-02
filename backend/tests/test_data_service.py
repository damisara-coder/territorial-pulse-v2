from __future__ import annotations

import pytest

from core.errors import (
    DataSourceUnavailableError,
    InvalidDataFileError,
    TerritoryNotFoundError,
    YearNotAvailableError,
)
from services.data_service import DataService
from tests.conftest import FIXTURE_TERRITORIAL, record


@pytest.fixture
def service() -> DataService:
    return DataService(FIXTURE_TERRITORIAL)


def test_regions(service):
    regions = service.regions()
    assert [r.region for r in regions] == ["Tanger-Tetouan-Al Hoceima"]
    assert regions[0].territory_count == 8


def test_territories_filters(service):
    assert len(service.territories()) == 8
    assert service.territories(region="Région inexistante") == []
    assert len(service.territories(year=2023)) == 8
    assert service.territories(year=1999) == []
    first = service.territories()[0]
    assert first.years_available == [2023, 2024] and first.latest_year == 2024


def test_history_is_sorted_and_record_defaults_to_latest_year(service):
    history = service.history("TNG-01")
    assert [r.year for r in history] == [2023, 2024]
    assert service.record("TNG-01").year == 2024
    assert service.record("TNG-01", 2023).year == 2023


def test_missing_values_stay_null(service):
    assert service.record("TNG-04").indicators["unemployment_rate"] is None


def test_unknown_territory_and_year(service):
    with pytest.raises(TerritoryNotFoundError):
        service.history("XXX-99")
    with pytest.raises(YearNotAvailableError) as exc:
        service.record("TNG-01", 1999)
    assert exc.value.details["years_available"] == [2023, 2024]


def test_panel_never_borrows_another_year(write_json):
    path = write_json(
        "data.json",
        {"metadata": {"is_mock": True}, "records": [record("A", 2024), record("B", 2023)]},
    )
    service = DataService(path)
    assert [r.territory_id for r in service.panel()] == ["A"]  # B n'a pas de donnée 2024
    assert [r.territory_id for r in service.panel(2023)] == ["B"]


def test_missing_file_is_reported_not_crashing(tmp_path):
    service = DataService(tmp_path / "absent.json")
    status = service.status()
    assert status.available is False and status.error.startswith("data_source_unavailable")
    with pytest.raises(DataSourceUnavailableError):
        service.dataset()


def test_invalid_record_is_rejected(write_json):
    path = write_json("bad.json", {"metadata": {}, "records": [record(year="deux-mille")]})
    with pytest.raises(InvalidDataFileError) as exc:
        DataService(path).dataset()
    assert exc.value.details["invalid_count"] == 1


def test_duplicates_are_rejected(write_json):
    path = write_json("dup.json", {"records": [record("A"), record("A")]})
    with pytest.raises(InvalidDataFileError) as exc:
        DataService(path).dataset()
    assert exc.value.details["duplicates"] == ["A/2024"]


def test_unexpected_structure_is_explained(write_json):
    path = write_json("shape.json", {"metadata": {}, "data": []})
    with pytest.raises(InvalidDataFileError) as exc:
        DataService(path).dataset()
    assert exc.value.details["found"] == ["data", "metadata"]


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"metadata": {"is_mock": False}, "records": [record()]}, "real"),
        ({"metadata": {"is_mock": True}, "records": [record()]}, "mock"),
        ({"metadata": {}, "records": [record()]}, "undeclared"),
        ([record()], "undeclared"),
    ],
)
def test_nature_detection_outside_known_folders(write_json, payload, expected):
    assert DataService(write_json("n.json", payload)).status().nature == expected


def test_extra_fields_from_person_1_are_preserved(write_json):
    path = write_json("x.json", {"records": [record(indicator_years={"population": 2024})]})
    rec = DataService(path).record("T-01")
    assert rec.model_dump()["indicator_years"] == {"population": 2024}
