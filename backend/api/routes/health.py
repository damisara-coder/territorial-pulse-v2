from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import ServiceDep
from api.schemas.responses import HealthResponse

router = APIRouter(tags=["Système"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="État des sources de données",
    description=(
        "Indique si les données territoriales et les résultats Analytics sont disponibles, "
        "leur nature (`dev_fixture`, `mock`, `real`, `undeclared`) et les incohérences détectées "
        "entre les deux sources. Répond toujours 200 : `status` vaut `degraded` en cas de problème."
    ),
)
def get_health(service: ServiceDep) -> HealthResponse:
    return service.health()
