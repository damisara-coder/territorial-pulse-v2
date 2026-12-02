"""Adaptateur vers les résultats Analytics (contrat B — Personne 2).

C'est le SEUL point de branchement entre le backend et le module Analytics.
Le backend ne recalcule ni pulse_score, ni sous-scores, ni tendance, ni
recommandations : il lit les résultats fournis et les sert tels quels.

Mode actuel : lecture d'un fichier JSON de résultats (fixture de dev par défaut).
Si la Personne 2 expose plutôt des fonctions Python, une seconde implémentation
de `AnalyticsProvider` sera ajoutée ici, sans toucher aux routes.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from pydantic import ValidationError

from api.schemas.analytics import AnalyticsResult
from api.schemas.responses import SourceStatus
from core.config import get_settings
from core.errors import InvalidDataFileError, TerritorialPulseError
from services.json_source import JsonSource, Loaded


class AnalyticsProvider(Protocol):
    """Interface attendue par le reste du backend, quelle que soit la source des résultats."""

    def status(self) -> SourceStatus: ...

    def results(self) -> dict[str, AnalyticsResult]: ...


def parse_results(items: list[Any]) -> dict[str, AnalyticsResult]:
    """Valide chaque résultat contre le contrat B et refuse les doublons de territory_id."""
    errors: list[dict[str, Any]] = []
    results: dict[str, AnalyticsResult] = {}
    duplicates: list[str] = []

    for index, item in enumerate(items):
        try:
            result = AnalyticsResult.model_validate(item)
        except ValidationError as exc:
            errors.append({"index": index, "errors": exc.errors(include_url=False, include_context=False)})
            continue
        if result.territory_id in results:
            duplicates.append(result.territory_id)
            continue
        results[result.territory_id] = result

    if errors:
        raise InvalidDataFileError(
            "Des résultats ne respectent pas le contrat Analytics.",
            {"invalid_results": errors[:10], "invalid_count": len(errors)},
        )
    if duplicates:
        raise InvalidDataFileError(
            "Plusieurs résultats pour un même territory_id.", {"duplicates": duplicates}
        )
    return results


class FileAnalyticsProvider:
    """Résultats lus dans un fichier JSON : {"metadata": {...}, "results": [...]}."""

    def __init__(self, path: Path) -> None:
        self._source: JsonSource[dict[str, AnalyticsResult]] = JsonSource(path, "results", parse_results)

    def loaded(self) -> Loaded[dict[str, AnalyticsResult]]:
        return self._source.load()

    def status(self) -> SourceStatus:
        return self._source.status()

    def results(self) -> dict[str, AnalyticsResult]:
        return self._source.load().content


class AnalyticsService:
    """Accès aux résultats, avec dégradation propre : si l'Analytics est indisponible,
    les méthodes de lecture renvoient « aucun résultat » au lieu de faire échouer
    toute la réponse (les indicateurs bruts restent affichables)."""

    def __init__(self, provider: AnalyticsProvider) -> None:
        self._provider = provider

    def status(self) -> SourceStatus:
        return self._provider.status()

    def results_or_empty(self) -> dict[str, AnalyticsResult]:
        try:
            return self._provider.results()
        except TerritorialPulseError:
            return {}

    def result_for(self, territory_id: str) -> AnalyticsResult | None:
        return self.results_or_empty().get(territory_id)


@lru_cache(maxsize=1)
def get_analytics_service() -> AnalyticsService:
    return AnalyticsService(FileAnalyticsProvider(get_settings().analytics_results_path))
