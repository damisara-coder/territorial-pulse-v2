"""Limites géographiques servies par GET /api/geo/territories."""

from __future__ import annotations

import json

import pytest

import services.geo_service as geo_module
from core.config import REFERENCE_BOUNDARIES_PATH, REPO_ROOT
from scripts.build_reference_boundaries import TOWNS, inside, polygons_of, signed_area
from services.analytics_service import AnalyticsService, FileAnalyticsProvider
from services.api_service import ApiService
from services.data_service import DataService
from services.geo_service import EXTRACTION_COMMAND, GeoService
from tests.conftest import FIXTURE_ANALYTICS, FIXTURE_TERRITORIAL

SQUARE = {"type": "Polygon", "coordinates": [[[-5.9, 35.7], [-5.7, 35.7], [-5.7, 35.9], [-5.9, 35.7]]]}


def feature(tid: str) -> dict:
    return {"type": "Feature", "properties": {"shapeName": f"Nom {tid}", "territory_id": tid}, "geometry": SQUARE}


def api_with_geo(path) -> ApiService:
    return ApiService(
        DataService(FIXTURE_TERRITORIAL), AnalyticsService(FileAnalyticsProvider(FIXTURE_ANALYTICS)), GeoService(path)
    )


def test_missing_file_is_reported_with_the_command(tmp_path):
    geo = api_with_geo(tmp_path / "absent.geojson").geo_territories()
    assert geo.available is False and geo.geojson is None
    assert EXTRACTION_COMMAND in geo.reason


def test_boundaries_are_served_untouched(write_json):
    metadata = {"source_id": "GEOBOUNDARIES-MAR-ADM2", "licence": "CC BY 4.0", "avertissement": "Limites OSM 2017."}
    features = [feature(f"TNG-0{i}") for i in range(1, 7)]
    path = write_json("b.geojson", {"type": "FeatureCollection", "metadata": metadata, "features": features})
    geo = api_with_geo(path).geo_territories()
    assert geo.available is True
    assert geo.geojson == {"type": "FeatureCollection", "features": features}
    assert geo.source["licence"] == "CC BY 4.0" and geo.source["avertissement"] == "Limites OSM 2017."
    assert geo.unmatched_territory_ids == ["TNG-07", "TNG-08"]


def test_invalid_features_make_the_map_unavailable_not_the_api(write_json):
    broken = {"type": "Feature", "properties": {"shapeName": "X"}, "geometry": SQUARE}
    path = write_json("b.geojson", {"type": "FeatureCollection", "features": [broken]})
    geo = api_with_geo(path).geo_territories()
    assert geo.available is False and "invalid_data_file" in geo.reason


# --- Limites de référence versionnées ---------------------------------------------------

REFERENCE = REPO_ROOT / REFERENCE_BOUNDARIES_PATH


@pytest.fixture(scope="module")
def reference() -> dict:
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


def test_pipeline_file_is_preferred_then_reference(write_json, monkeypatch):
    pipeline = write_json("p.geojson", {"type": "FeatureCollection", "features": [feature("TNG-01")]})
    monkeypatch.setattr(geo_module, "latest_boundaries_file", lambda: pipeline)
    assert api_with_geo_reference(None).geo_territories().origin == "pipeline"
    monkeypatch.setattr(geo_module, "latest_boundaries_file", lambda: None)
    geo = api_with_geo_reference(None).geo_territories()
    assert geo.available is True and geo.origin == "reference" and geo.file == REFERENCE_BOUNDARIES_PATH
    assert geo.context is not None and geo.context["features"]
    assert geo.unmatched_territory_ids == []


def api_with_geo_reference(path) -> ApiService:
    return ApiService(
        DataService(FIXTURE_TERRITORIAL),
        AnalyticsService(FileAnalyticsProvider(FIXTURE_ANALYTICS)),
        GeoService(path, REFERENCE),
    )


def test_reference_covers_exactly_the_eight_real_territories(reference):
    real = json.loads((REPO_ROOT / "data/processed/territorial_data.json").read_text(encoding="utf-8"))
    real_ids = {t["territory_id"] for t in real["territories"]}
    ids = [f["properties"]["territory_id"] for f in reference["features"]]
    assert sorted(ids) == sorted(real_ids) and len(ids) == 8
    assert all(f["properties"]["iso_3166_2"].startswith("MA-") for f in reference["features"])
    assert all("territory_id" not in f["properties"] for f in reference["context"]["features"])


def test_reference_declares_its_source_and_passed_its_checks(reference):
    meta = reference["metadata"]
    assert meta["licence"] == "ODbL 1.0" and "OpenStreetMap" in meta["attribution"]
    assert len(meta["commit_source"]) == 40 and len(meta["sha256_source"]) == 64
    assert meta["controle_villes"]["correctes"] == meta["controle_villes"]["villes"] == len(TOWNS)
    assert meta["controle_hcp"]["label_agreement"] >= 0.9


def test_reference_geometry_places_towns_and_excludes_ceuta(reference):
    layers = {f["properties"]["territory_id"]: polygons_of(f["geometry"]) for f in reference["features"]}
    for name, expected, lat, lon in TOWNS:
        assert [tid for tid, polys in layers.items() if inside((lon, lat), polys)] == [expected], name
    ceuta = (-5.3162, 35.8894)  # ville autonome espagnole, enclavée contre M'diq-Fnideq
    assert not any(inside(ceuta, polys) for polys in layers.values())


def test_reference_rings_follow_rfc7946(reference):
    for f in reference["features"]:
        for polygon in polygons_of(f["geometry"]):
            assert signed_area(polygon[0]) > 0
            assert all(signed_area(hole) < 0 for hole in polygon[1:])
