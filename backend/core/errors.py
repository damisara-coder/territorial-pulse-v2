"""Exceptions métier du backend.

Les services lèvent ces exceptions sans rien savoir de HTTP.
La traduction en codes HTTP est faite à un seul endroit, dans main.py.
"""

from __future__ import annotations

from typing import Any


class TerritorialPulseError(Exception):
    """Base de toutes les erreurs métier."""

    code: str = "internal_error"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class TerritoryNotFoundError(TerritorialPulseError):
    """Un ou plusieurs territory_id demandés n'existent pas dans les données."""

    code = "territory_not_found"


class YearNotAvailableError(TerritorialPulseError):
    """L'année demandée n'existe pas pour ce territoire."""

    code = "year_not_available"


class InvalidParameterError(TerritorialPulseError):
    """Paramètre de requête valide en type mais incohérent (ex. ids en double)."""

    code = "validation_error"


class DataSourceUnavailableError(TerritorialPulseError):
    """Le fichier de données est absent ou illisible."""

    code = "data_source_unavailable"


class InvalidDataFileError(TerritorialPulseError):
    """Le fichier existe mais ne respecte pas le contrat attendu."""

    code = "invalid_data_file"
