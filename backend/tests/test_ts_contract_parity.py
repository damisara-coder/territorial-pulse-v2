"""Les types TypeScript du frontend restent alignés sur les schémas Pydantic.

Évite qu'un champ soit renommé d'un côté et pas de l'autre.
"""

from __future__ import annotations

import re

import pytest
from pydantic import BaseModel

from api.schemas import analytics, responses, territory
from core.config import REPO_ROOT

TS_FILE = REPO_ROOT / "frontend" / "src" / "types" / "contracts.ts"

PAIRS: list[tuple[type[BaseModel], str]] = [
    (territory.TerritorialRecord, "TerritorialRecord"),
    (analytics.Trend, "Trend"),
    (analytics.Recommendation, "Recommendation"),
    (analytics.AnalyticsResult, "AnalyticsResult"),
    (responses.SourceStatus, "SourceStatus"),
    (responses.Meta, "Meta"),
    (responses.TerritoryRef, "TerritoryRef"),
    (responses.RankInfo, "RankInfo"),
    (responses.HealthResponse, "HealthResponse"),
    (responses.RegionItem, "RegionItem"),
    (responses.RegionsResponse, "RegionsResponse"),
    (responses.TerritorySummary, "TerritorySummary"),
    (responses.TerritoriesResponse, "TerritoriesResponse"),
    (responses.DashboardResponse, "DashboardResponse"),
    (responses.IndicatorsResponse, "IndicatorsResponse"),
    (responses.RankingItem, "RankingItem"),
    (responses.RankingResponse, "RankingResponse"),
    (responses.CompareItem, "CompareItem"),
    (responses.CompareResponse, "CompareResponse"),
    (responses.TerritoryRecommendations, "TerritoryRecommendations"),
    (responses.RecommendationsListResponse, "RecommendationsListResponse"),
    (responses.AnalyticsSummaryResponse, "AnalyticsSummaryResponse"),
    (responses.GeoResponse, "GeoResponse"),
]


def _ts_fields(source: str, name: str) -> set[str]:
    match = re.search(rf"export interface {name}\b[^{{]*\{{(.*?)\n\}}", source, re.S)
    assert match, f"Interface {name} absente de contracts.ts"
    body = re.sub(r"/\*.*?\*/", "", match.group(1), flags=re.S)
    return set(re.findall(r"^\s*(\w+)\??:", body, re.M))


@pytest.mark.parametrize(("model", "ts_name"), PAIRS, ids=[p[1] for p in PAIRS])
def test_ts_interface_matches_pydantic_model(model, ts_name):
    source = TS_FILE.read_text(encoding="utf-8")
    assert _ts_fields(source, ts_name) == set(model.model_fields)


def test_recommendations_response_extends_territory_recommendations():
    source = TS_FILE.read_text(encoding="utf-8")
    assert "interface RecommendationsResponse extends TerritoryRecommendations" in source
    assert set(responses.RecommendationsResponse.model_fields) == set(
        responses.TerritoryRecommendations.model_fields
    ) | {"meta"}
