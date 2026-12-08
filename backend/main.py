"""Point d'entrée de l'API Territorial Pulse.

Lancement (depuis backend/) :
    uvicorn main:app --reload
Documentation : http://localhost:8000/docs
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.routes import (
    analytics,
    compare,
    dashboard,
    geo,
    health,
    indicators,
    ranking,
    recommendations,
    regions,
    territories,
)
from api.schemas.responses import ErrorDetail, ErrorResponse
from core.config import get_settings
from core.errors import (
    DataSourceUnavailableError,
    InvalidDataFileError,
    InvalidParameterError,
    TerritorialPulseError,
    TerritoryNotFoundError,
    YearNotAvailableError,
)

logger = logging.getLogger("territorial_pulse")

API_VERSION = "0.2.0-provisoire"

DESCRIPTION = """
API du baromètre de l'économie territoriale **Territorial Pulse**.

L'API **expose et organise** les données territoriales (Personne 1) et les résultats
Analytics (Personne 2). Elle ne calcule aucun score, aucune tendance ni aucune recommandation.

### Nature des données
Chaque réponse contient un bloc `meta` qui indique la nature des données servies :

| `nature` | Signification |
|---|---|
| `dev_fixture` | Données **fictives** de développement (par défaut) |
| `mock` | Données **fictives** de l'équipe |
| `real` | Données déclarées réelles (`is_mock: false`) |
| `undeclared` | Nature non déclarée — jamais présentée comme réelle |

Le **Pulse Score** est relatif au panel de territoires (`meta.panel_size`), pas une note absolue.

### Erreurs
Toutes les erreurs ont la forme `{"error": {"code", "message", "details"}}`.

*Contrat provisoire : voir `backend/docs/api_endpoints.md`.*
"""

OPENAPI_TAGS = [
    {"name": "Système", "description": "État du service et des sources de données."},
    {"name": "Territoires", "description": "Régions et territoires disponibles."},
    {"name": "Dashboard", "description": "Vue principale d'un territoire."},
    {"name": "Indicateurs", "description": "Historique des indicateurs (données de la Personne 1)."},
    {"name": "Classement", "description": "Classement selon le Pulse Score fourni par l'Analytics."},
    {"name": "Comparaison", "description": "Comparaison de 2 à 5 territoires."},
    {"name": "Recommandations", "description": "Pistes d'action produites par l'Analytics, servies telles quelles."},
    {"name": "Analyse", "description": "Méthodologie et synthèse du moteur d'analyse de la Personne 2."},
    {"name": "Géographie", "description": "Limites des territoires produites par la Personne 1."},
]

HTTP_STATUS_BY_ERROR: list[tuple[type[TerritorialPulseError], int]] = [
    (TerritoryNotFoundError, 404),
    (YearNotAvailableError, 404),
    (InvalidParameterError, 422),
    (DataSourceUnavailableError, 503),
    (InvalidDataFileError, 503),
]


def error_response(status_code: int, code: str, message: str, details: dict[str, Any] | None = None) -> JSONResponse:
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, details=jsonable_encoder(details or {})))
    return JSONResponse(status_code=status_code, content=body.model_dump())


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=API_VERSION,
        description=DESCRIPTION,
        openapi_tags=OPENAPI_TAGS,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    routers = (health, regions, territories, dashboard, indicators, ranking, compare, recommendations, analytics, geo)
    for module in routers:
        app.include_router(module.router, prefix=settings.api_prefix)

    # ------------------------------------------------------------ erreurs → HTTP (un seul endroit)

    @app.exception_handler(TerritorialPulseError)
    async def handle_domain_error(_: Request, exc: TerritorialPulseError) -> JSONResponse:
        status_code = next((s for cls, s in HTTP_STATUS_BY_ERROR if isinstance(exc, cls)), 500)
        if status_code >= 500:
            logger.warning("%s: %s %s", exc.code, exc.message, exc.details)
        return error_response(status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{k: e.get(k) for k in ("type", "loc", "msg", "input")} for e in exc.errors()]
        return error_response(422, "validation_error", "Paramètres de requête invalides.", {"errors": errors})

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return error_response(404, "not_found", "Ressource introuvable.")
        return error_response(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Erreur inattendue", exc_info=exc)
        return error_response(500, "internal_error", "Erreur interne du serveur.")

    return app


app = create_app()
