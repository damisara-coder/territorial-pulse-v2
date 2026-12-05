from __future__ import annotations

from fastapi import APIRouter

from api.routes.common import ServiceDep, error_responses
from api.schemas.responses import GeoResponse

router = APIRouter(tags=["Géographie"])


@router.get(
    "/geo/territories",
    response_model=GeoResponse,
    summary="Limites géographiques des territoires",
    description=(
        "Polygones des territoires produits par le pipeline de la Personne 1 "
        "(geoBoundaries ADM2, licence CC BY 4.0), transmis tels quels avec leur bloc de "
        "provenance. Le fichier n'est pas versionné : tant qu'il n'a pas été produit "
        "(`python -m data_pipeline.scripts.extract_boundaries`), la réponse vaut "
        "`available: false` avec la raison, et l'interface affiche une grille de remplacement."
    ),
    responses=error_responses(503),
)
def get_geo_territories(service: ServiceDep) -> GeoResponse:
    return service.geo_territories()
