from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import ServiceDep, error_responses
from api.schemas.responses import RegionsResponse

router = APIRouter(tags=["Territoires"])


@router.get(
    "/regions",
    response_model=RegionsResponse,
    summary="Liste des régions",
    description="Régions présentes dans les données territoriales, avec le nombre de territoires de chacune.",
    responses=error_responses(503),
)
def list_regions(service: ServiceDep) -> RegionsResponse:
    return service.regions()
