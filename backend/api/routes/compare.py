from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from api.routes.common import ServiceDep, YearQuery, error_responses
from api.schemas.responses import CompareResponse

router = APIRouter(tags=["Comparaison"])


@router.get(
    "/compare",
    response_model=CompareResponse,
    summary="Comparer plusieurs territoires",
    description=(
        "Indicateurs, sources et résultats Analytics de 2 à 5 territoires pour une même année. "
        "Les écarts ne sont pas calculés par l'API. Erreurs : 422 si moins de 2, plus de 5 "
        "ou des identifiants en double ; 404 si des identifiants sont inconnus "
        "(`details.unknown_ids`) ou si un territoire n'a pas de donnée pour l'année demandée."
    ),
    responses=error_responses(404, 422, 503),
)
def compare_territories(
    service: ServiceDep,
    ids: Annotated[
        str,
        Query(
            min_length=1,
            description="Identifiants séparés par des virgules (2 à 5).",
            examples=["TNG-01,TNG-03"],
        ),
    ],
    year: YearQuery = None,
) -> CompareResponse:
    return service.compare(ids, year)
