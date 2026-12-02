from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import ServiceDep, TerritoryIdPath, error_responses
from api.schemas.responses import IndicatorsResponse

router = APIRouter(tags=["Indicateurs"])


@router.get(
    "/indicators/{territory_id}",
    response_model=IndicatorsResponse,
    summary="Historique des indicateurs d'un territoire",
    description=(
        "Tous les enregistrements du territoire, par année croissante, au format du contrat "
        "des données territoriales. Une valeur manquante reste `null` : elle n'est jamais "
        "remplacée par celle d'une autre année."
    ),
    responses=error_responses(404, 422, 503),
)
def get_indicators(territory_id: TerritoryIdPath, service: ServiceDep) -> IndicatorsResponse:
    return service.indicators(territory_id)
