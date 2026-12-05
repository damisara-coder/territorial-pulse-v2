"""Tests HTTP des 9 endpoints (FastAPI TestClient).

Nécessitent fastapi et httpx (requirements.txt). Ils sont ignorés si ces paquets
ne sont pas installés, pour que les tests des services restent exécutables partout.
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from services.api_service import ApiService, get_api_service  # noqa: E402
from tests.conftest import record  # noqa: E402
from tests.test_api_service import analytics_result, make_service  # noqa: E402


@pytest.fixture
def client():
    # lambda sans paramètre : FastAPI prendrait les paramètres de make_service pour des query params
    service = make_service()
    app.dependency_overrides[get_api_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def use_service(service: ApiService) -> None:
    app.dependency_overrides[get_api_service] = lambda: service


def assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code, response.text
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    return body["error"]


def assert_fictive_meta(body: dict) -> None:
    assert body["meta"]["territorial_data"]["nature"] == "dev_fixture"
    assert body["meta"]["analytics"]["nature"] == "dev_fixture"
    assert body["meta"]["panel_size"] == 8


# ---------------------------------------------------------------- 200 sur les 9 endpoints


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["territorial_data"]["is_mock"] is True


def test_regions(client):
    body = client.get("/api/regions").json()
    assert body["items"] == [{"region": "Tanger-Tétouan-Al Hoceïma", "territory_count": 8}]
    assert_fictive_meta(body)


def test_territories_with_filters(client):
    assert len(client.get("/api/territories").json()["items"]) == 8
    assert client.get("/api/territories", params={"region": "Inconnue"}).json()["items"] == []
    assert client.get("/api/territories", params={"year": 2023}).json()["meta"]["period"] == "2023"


def test_dashboard(client):
    response = client.get("/api/dashboard/TNG-01")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"territory", "indicators", "sources", "indicator_years", "analytics", "rank", "meta"}
    assert set(body["territory"]) == {"territory_id", "region", "territory_name", "admin_code", "year"}
    assert body["territory"]["admin_code"] is None
    # Une année par indicateur, sur les mêmes clés que les valeurs (contrat de données §3.2).
    assert set(body["indicator_years"]) == set(body["indicators"])
    assert body["indicator_years"] == {
        "unemployment_rate": 2024,
        "population": 2024,
        "establishment_count": 2024,
        "tourism_activity": 2024,
        "night_lights": 2024,
    }
    assert body["analytics"]["pulse_score"] == 81
    # Fixture de développement : pas de rang fourni par un moteur → tri du score, sans intervalle.
    assert body["rank"] == {"position": 1, "total": 8, "method": "pulse_score_order", "rank_interval": None}
    assert body["indicators"]["population"] == 1068000
    assert_fictive_meta(body)


def test_dashboard_missing_values_are_null(client):
    body = client.get("/api/dashboard/TNG-04").json()
    assert body["indicators"]["unemployment_rate"] is None
    assert body["sources"]["unemployment_rate"] is None
    assert body["indicator_years"]["unemployment_rate"] is None  # pas d'année pour une valeur non mesurée
    assert body["indicator_years"]["establishment_count"] == 2024
    assert body["analytics"]["scores"]["employment"] is None


def test_dashboard_previous_year(client):
    body = client.get("/api/dashboard/TNG-01", params={"year": 2023}).json()
    assert body["territory"]["year"] == 2023 and body["analytics"] is None and body["rank"] is None
    assert set(body["indicator_years"].values()) == {2023}  # années de l'enregistrement demandé


def test_indicators(client):
    body = client.get("/api/indicators/TNG-06").json()
    assert [r["year"] for r in body["history"]] == [2023, 2024]
    for rec in body["history"]:
        assert {"admin_code", "indicator_years"} <= set(rec)
        assert set(rec["indicator_years"]) == set(rec["indicators"])
    assert body["history"][1]["indicators"]["unemployment_rate"] is None


def test_ranking(client):
    body = client.get("/api/ranking", params={"limit": 3}).json()
    assert len(body["items"]) == 3 and body["total"] == 8
    assert [i["position"] for i in body["items"]] == [1, 2, 3]
    assert body["method"] == "pulse_score_order"


def test_compare(client):
    body = client.get("/api/compare", params={"ids": "TNG-01,TNG-03"}).json()
    for item in body["territories"]:
        assert set(item) == {"territory", "indicators", "sources", "indicator_years", "analytics"}
    assert [t["territory"]["territory_id"] for t in body["territories"]] == ["TNG-01", "TNG-03"]
    assert body["year"] == 2024


def test_recommendations_for_territory(client):
    body = client.get("/api/recommendations/TNG-05").json()
    assert body["pulse_score"] == 41
    assert {"title", "priority", "reason", "actions"} <= set(body["recommendations"][0])


def test_recommendations_list(client):
    body = client.get("/api/recommendations", params={"priority": "high"}).json()
    assert body["items"]
    assert all(r["priority"] == "high" for item in body["items"] for r in item["recommendations"])


# ---------------------------------------------------------------- erreurs


def test_unknown_territory(client):
    for url in ("/api/dashboard/XXX-99", "/api/indicators/XXX-99", "/api/recommendations/XXX-99"):
        assert_error(client.get(url), 404, "territory_not_found")


def test_unknown_year(client):
    error = assert_error(client.get("/api/dashboard/TNG-01", params={"year": 1999}), 404, "year_not_available")
    assert error["details"]["years_available"] == [2023, 2024]


@pytest.mark.parametrize("ids", ["TNG-01", "TNG-01,TNG-01", "TNG-01,TNG-02,TNG-03,TNG-04,TNG-05,TNG-06"])
def test_compare_invalid_count_or_duplicates(client, ids):
    assert_error(client.get("/api/compare", params={"ids": ids}), 422, "validation_error")


def test_compare_unknown_ids(client):
    error = assert_error(client.get("/api/compare", params={"ids": "TNG-01,XXX-99"}), 404, "territory_not_found")
    assert error["details"]["unknown_ids"] == ["XXX-99"]


@pytest.mark.parametrize(
    "url",
    [
        "/api/compare",
        "/api/ranking?limit=0",
        "/api/ranking?limit=101",
        "/api/dashboard/TNG-01?year=abc",
        "/api/territories?year=1800",
    ],
)
def test_query_validation_uses_unique_error_format(client, url):
    error = assert_error(client.get(url), 422, "validation_error")
    assert error["details"]["errors"]


def test_unknown_route(client):
    assert_error(client.get("/api/inexistant"), 404, "not_found")


def test_data_file_unavailable(client, tmp_path):
    use_service(make_service(data_path=tmp_path / "absent.json"))
    assert_error(client.get("/api/regions"), 503, "data_source_unavailable")
    assert client.get("/api/health").json()["status"] == "degraded"


def test_data_file_invalid(client, write_json):
    use_service(make_service(data_path=write_json("bad.json", {"territories": [record(year="x")]})))
    error = assert_error(client.get("/api/territories"), 503, "invalid_data_file")
    assert error["details"]["invalid_count"] == 1


def test_analytics_unavailable_degrades_gracefully(client, tmp_path):
    use_service(make_service(analytics_path=tmp_path / "absent.json"))
    body = client.get("/api/dashboard/TNG-01").json()
    assert body["analytics"] is None and body["indicators"]["population"] is not None
    assert body["meta"]["analytics"]["available"] is False


def test_unexpected_error_is_hidden(tmp_path):
    class Broken(ApiService):
        def regions(self):
            raise RuntimeError("détail interne à ne pas exposer")

    healthy = make_service()
    app.dependency_overrides[get_api_service] = lambda: Broken(healthy.data, healthy.analytics)
    with TestClient(app, raise_server_exceptions=False) as client:
        error = assert_error(client.get("/api/regions"), 500, "internal_error")
    app.dependency_overrides.clear()
    assert "détail interne" not in error["message"]


# ---------------------------------------------------------------- contrat


def test_fields_not_yet_in_contract_pass_through_http(client, write_json):
    rec = {"title": "T", "priority": "high", "reason": "R", "actions": [], "signal": "S", "evidence": ["x"]}
    data = write_json("d.json", {"metadata": {"is_mock": True}, "territories": [record("A"), record("B")]})
    results = [analytics_result("A", 50, recommendations=[rec])]
    res = write_json("r.json", {"metadata": {"is_mock": True}, "results": results})
    use_service(make_service(data, res))
    body = client.get("/api/recommendations/A").json()
    assert body["recommendations"][0]["signal"] == "S"
    assert body["recommendations"][0]["evidence"] == ["x"]


def test_cors_allows_vite_dev_server(client):
    response = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


# ---------------------------------------------------------------- documentation Swagger

EXPECTED_PATHS = {
    "/api/health",
    "/api/regions",
    "/api/territories",
    "/api/dashboard/{territory_id}",
    "/api/indicators/{territory_id}",
    "/api/ranking",
    "/api/compare",
    "/api/recommendations",
    "/api/recommendations/{territory_id}",
    "/api/analytics/summary",
    "/api/geo/territories",
}


def test_openapi_documents_every_endpoint(client):
    schema = client.get("/openapi.json").json()
    assert set(schema["paths"]) == EXPECTED_PATHS
    for path, operations in schema["paths"].items():
        assert set(operations) == {"get"}, path
        operation = operations["get"]
        assert operation["summary"] and operation["description"] and operation["tags"], path


def test_openapi_documents_unique_error_format(client):
    schema = client.get("/openapi.json").json()
    dashboard = schema["paths"]["/api/dashboard/{territory_id}"]["get"]["responses"]
    for status in ("404", "422", "503"):
        ref = dashboard[status]["content"]["application/json"]["schema"]["$ref"]
        assert ref.endswith("/ErrorResponse")


def test_swagger_ui_is_served(client):
    assert client.get("/docs").status_code == 200


# ---------------------------------------------------------------- contrat de données v0.3.0


def test_dashboard_http_exposes_indicator_years_and_admin_code(client):
    body = client.get("/api/dashboard/TNG-02").json()
    assert body["territory"]["admin_code"] is None
    assert body["indicator_years"]["tourism_activity"] == 2023
    assert body["indicator_years"]["population"] == 2024
    assert isinstance(body["indicators"]["population"], int)


def test_compare_http_exposes_indicator_years(client):
    body = client.get("/api/compare", params={"ids": "TNG-02,TNG-04"}).json()
    years = {t["territory"]["territory_id"]: t["indicator_years"] for t in body["territories"]}
    assert years["TNG-02"]["tourism_activity"] == 2023
    assert years["TNG-04"]["unemployment_rate"] is None


# ---------------------------------------------------------------- moteur d'analyse (Personne 2)


def test_analytics_summary_with_dev_fixture(client):
    body = client.get("/api/analytics/summary").json()
    assert body["available"] is False
    assert body["engine_meta"] is None and body["methodology"] is None
    assert_fictive_meta(body)


def test_geo_endpoint_answers_even_without_boundaries(client):
    body = client.get("/api/geo/territories").json()
    assert isinstance(body["available"], bool)
    assert body["available"] or body["reason"]
    assert_fictive_meta(body)
