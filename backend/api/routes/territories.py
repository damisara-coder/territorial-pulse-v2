from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import RegionQuery, ServiceDep, YearQuery, error_responses
from api.schemas.responses import TerritoriesResponse

router = APIRouter(tags=["Territoires"])


@router.get(
    "/territories",
    response_model=TerritoriesResponse,
    summary="Liste des territoires",
    description=(
        "Territoires disponibles avec leurs années de données. "
        "`year` ne garde que les territoires ayant des données pour cette année."
    ),
    responses=error_responses(422, 503),
)
def list_territories(service: ServiceDep, region: RegionQuery = None, year: YearQuery = None) -> TerritoriesResponse:
    return service.territories(region=region, year=year)
