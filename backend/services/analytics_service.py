"""Adaptateur vers les résultats Analytics (contrat B — Personne 2).

C'est le SEUL point de branchement entre le backend et le module Analytics.
Le backend ne recalcule ni pulse_score, ni sous-scores, ni tendance, ni
recommandations : il lit les résultats fournis et les sert tels quels.

Formats lus :
- la sortie du moteur de la Personne 2 (`python -m analytics.pipeline.run`) :
  outputs/analytics.json = {"meta": {...}, "territories": [...], "methodology": {...}, ...}.
  La nature des résultats vient de `meta.is_synthetic` ; les autres blocs du moteur
  (méthodologie, synthèse régionale, typologie, validation…) sont conservés tels quels ;
- la fixture de développement : {"metadata": {...}, "results": [...]}.
Le backend n'importe pas le code du moteur : il lit ses résultats, ce qui évite de
recalculer quoi que ce soit et de dépendre de pandas ou de scikit-learn.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from pydantic import ValidationError

from api.schemas.analytics import AnalyticsResult
from api.schemas.responses import SourceStatus
from api.schemas.territory import DatasetMetadata
from core.config import get_settings
from core.errors import InvalidDataFileError, TerritorialPulseError
from services.json_source import JsonSource, Loaded


class AnalyticsProvider(Protocol):
    """Interface attendue par le reste du backend, quelle que soit la source des résultats."""

    def status(self) -> SourceStatus: ...

    def results(self) -> dict[str, AnalyticsResult]: ...

    def engine(self) -> dict[str, Any]: ...


ENGINE_PRODUCER = "Moteur d'analyse de la Personne 2 (analytics.pipeline.run)"


def read_engine_metadata(payload: dict[str, Any]) -> DatasetMetadata | None:
    """Métadonnées du moteur de la Personne 2 (bloc `meta`), traduites sans perte de sens.

    `is_synthetic: true` (panel fictif) → `is_mock: true`. Un fichier sans ce champ reste
    « non déclaré ». Le bloc `meta` complet reste disponible dans `engine()`.
    """
    meta = payload.get("meta")
    if "metadata" in payload or not isinstance(meta, dict):
        return None
    synthetic = meta.get("is_synthetic")
    return DatasetMetadata(
        is_mock=synthetic if isinstance(synthetic, bool) else None,
        warning=meta.get("warning"),
        generated_at=meta.get("generated_at"),
        producer=ENGINE_PRODUCER,
    )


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
    """Résultats lus dans un fichier JSON (sortie du moteur ou fixture de développement)."""

    def __init__(self, path: Path) -> None:
        self._source: JsonSource[dict[str, AnalyticsResult]] = JsonSource(
            path, ("results", "territories"), parse_results, read_metadata=read_engine_metadata
        )

    def loaded(self) -> Loaded[dict[str, AnalyticsResult]]:
        return self._source.load()

    def status(self) -> SourceStatus:
        return self._source.status()

    def results(self) -> dict[str, AnalyticsResult]:
        return self._source.load().content

    def engine(self) -> dict[str, Any]:
        """Blocs du moteur hors résultats par territoire (`meta`, `methodology`, …), tels quels."""
        return self._source.load().extras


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

    def engine_or_empty(self) -> dict[str, Any]:
        """Blocs globaux du moteur ; vide pour une fixture ou si les résultats sont indisponibles."""
        try:
            return self._provider.engine()
        except TerritorialPulseError:
            return {}

    def engine_meta(self) -> dict[str, Any]:
        meta = self.engine_or_empty().get("meta")
        return meta if isinstance(meta, dict) else {}


@lru_cache(maxsize=1)
def get_analytics_service() -> AnalyticsService:
    return AnalyticsService(FileAnalyticsProvider(get_settings().analytics_results_path))
