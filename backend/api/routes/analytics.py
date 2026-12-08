from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import ServiceDep, error_responses
from api.schemas.responses import AnalyticsSummaryResponse

router = APIRouter(tags=["Analyse"])


@router.get(
    "/analytics/summary",
    response_model=AnalyticsSummaryResponse,
    summary="Résumé du moteur d'analyse",
    description=(
        "Blocs globaux produits par le moteur d'analyse de la Personne 2, transmis tels quels : "
        "métadonnées (période, mode de données, avis sur l'indice partiel, capacités disponibles, "
        "qualité des données), méthodologie (formule, poids, normalisation, indicateurs), "
        "synthèse régionale et typologie. `available` vaut false si les résultats ne proviennent "
        "pas du moteur (fixture de développement)."
    ),
    responses=error_responses(503),
)
def get_analytics_summary(service: ServiceDep) -> AnalyticsSummaryResponse:
    return service.analytics_summary()
