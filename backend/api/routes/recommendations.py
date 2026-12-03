from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from api.routes.common import RegionQuery, ServiceDep, TerritoryIdPath, error_responses
from api.schemas.responses import RecommendationsListResponse, RecommendationsResponse

router = APIRouter(tags=["Recommandations"])

_DISCLAIMER = (
    "Les recommandations sont produites par le module Analytics et servies telles quelles. "
    "Ce sont des pistes à étudier, pas des décisions automatiques."
)


@router.get(
    "/recommendations",
    response_model=RecommendationsListResponse,
    summary="Recommandations de tous les territoires",
    description=(
        f"{_DISCLAIMER}\n\nPorte sur la dernière année disponible. `priority` filtre sur la valeur "
        "exacte fournie par l'Analytics. Les territoires sans recommandation après filtrage ne sont pas listés."
    ),
    responses=error_responses(422, 503),
)
def list_recommendations(
    service: ServiceDep,
    region: RegionQuery = None,
    priority: Annotated[str | None, Query(min_length=1, description="Ex. « high ».", examples=["high"])] = None,
) -> RecommendationsListResponse:
    return service.recommendations_list(region=region, priority=priority)


@router.get(
    "/recommendations/{territory_id}",
    response_model=RecommendationsResponse,
    summary="Recommandations d'un territoire",
    description=f"{_DISCLAIMER}\n\nListe vide et `pulse_score: null` si aucun résultat Analytics n'est disponible.",
    responses=error_responses(404, 422, 503),
)
def get_recommendations(territory_id: TerritoryIdPath, service: ServiceDep) -> RecommendationsResponse:
    return service.recommendations(territory_id)
