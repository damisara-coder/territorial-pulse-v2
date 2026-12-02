"""Éléments partagés par les routes : injection du service, paramètres, documentation des erreurs."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends, Path, Query

from api.schemas.responses import ErrorResponse
from services.api_service import ApiService, get_api_service

ServiceDep = Annotated[ApiService, Depends(get_api_service)]

TerritoryIdPath = Annotated[
    str,
    Path(
        min_length=1,
        max_length=64,
        description="Identifiant du territoire (`territory_id`), défini par la Personne 1.",
        examples=["TNG-01"],
    ),
]

YearQuery = Annotated[
    int | None,
    Query(ge=1900, le=2100, description="Année de référence. Par défaut : la plus récente disponible."),
]

RegionQuery = Annotated[
    str | None,
    Query(min_length=1, description="Filtre exact sur le champ `region`.", examples=["Tanger-Tetouan-Al Hoceima"]),
]

_ERROR_DESCRIPTIONS = {
    404: "Territoire ou année introuvable (`territory_not_found`, `year_not_available`).",
    422: "Paramètre invalide (`validation_error`).",
    503: "Source de données indisponible ou non conforme (`data_source_unavailable`, `invalid_data_file`).",
}


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """Documente dans Swagger les erreurs possibles d'une route, au format d'erreur unique."""
    return {code: {"model": ErrorResponse, "description": _ERROR_DESCRIPTIONS[code]} for code in status_codes}
