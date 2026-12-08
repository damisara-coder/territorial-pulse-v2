from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import ServiceDep, TerritoryIdPath, YearQuery, error_responses
from api.schemas.responses import DashboardResponse

router = APIRouter(tags=["Dashboard"])


@router.get(
    "/dashboard/{territory_id}",
    response_model=DashboardResponse,
    summary="Données principales du dashboard d'un territoire",
    description=(
        "Indicateurs et sources du territoire (données de la Personne 1, servies telles quelles), "
        "résultat Analytics (Personne 2, servi tel quel) et rang dans le panel.\n\n"
        "- `analytics` vaut `null` si aucun résultat n'existe pour ce territoire ou cette année "
        "(les résultats portent sur la dernière année disponible).\n"
        "- `rank` est un tri décroissant du `pulse_score` fourni : ce n'est pas un calcul.\n"
        "- Le Pulse Score est relatif au panel de `meta.panel_size` territoires."
    ),
    responses=error_responses(404, 422, 503),
)
def get_dashboard(territory_id: TerritoryIdPath, service: ServiceDep, year: YearQuery = None) -> DashboardResponse:
    return service.dashboard(territory_id, year)
