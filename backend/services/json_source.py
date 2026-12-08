"""Lecture d'un fichier JSON de données, avec cache et détection de sa nature.

Utilisé à la fois pour les données territoriales (Personne 1) et pour les
résultats Analytics (Personne 2). Le fichier est relu automatiquement s'il change
sur le disque : pas besoin de redémarrer le serveur quand un livrable est mis à jour.

Formes de fichier acceptées :

    {"metadata": {...}, "<items_key>": [ ... ], ...autres blocs}
    une liste JSON nue (pas de metadata → nature « undeclared »)

Un producteur qui décrit ses métadonnées autrement (ex. le moteur de la Personne 2,
bloc `meta` avec `is_synthetic`) fournit une fonction `read_metadata`. Les autres blocs
de premier niveau sont conservés tels quels dans `Loaded.extras`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Generic, TypeVar

from api.schemas.responses import DataNature, SourceStatus
from api.schemas.territory import DatasetMetadata
from core.config import REPO_ROOT
from core.errors import DataSourceUnavailableError, InvalidDataFileError, TerritorialPulseError

FIXTURES_DIR = (REPO_ROOT / "backend" / "fixtures").resolve()
TEAM_MOCK_DIR = (REPO_ROOT / "data" / "mock").resolve()

T = TypeVar("T")


def relative_to_repo(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def detect_nature(path: Path, metadata: DatasetMetadata) -> DataNature:
    """Détermine la nature des données sans jamais les promouvoir au rang de « réelles » par défaut.

    1. Un fichier de backend/fixtures/ est TOUJOURS une fixture de dev, quoi qu'il déclare.
    2. Un fichier de data/mock/ est TOUJOURS fictif, quoi qu'il déclare.
    3. Ailleurs, on suit `metadata.is_mock` : False → real, True → mock, absent → undeclared.
    """
    resolved = path.resolve()
    if resolved.is_relative_to(FIXTURES_DIR):
        return "dev_fixture"
    if resolved.is_relative_to(TEAM_MOCK_DIR):
        return "mock"
    if metadata.is_mock is False:
        return "real"
    if metadata.is_mock is True:
        return "mock"
    return "undeclared"


@dataclass(frozen=True)
class Loaded(Generic[T]):
    metadata: DatasetMetadata
    nature: DataNature
    content: T
    extras: dict[str, Any] = field(default_factory=dict)
    """Blocs de premier niveau autres que la liste et `metadata`, transmis sans modification."""


class JsonSource(Generic[T]):
    """Charge, valide et met en cache un fichier JSON.

    `parse` reçoit la liste d'éléments brute et renvoie l'objet métier validé.
    Il lève InvalidDataFileError si le contenu ne respecte pas le contrat.
    """

    def __init__(
        self,
        path: Path,
        items_key: str | tuple[str, ...],
        parse: Callable[[list[Any]], T],
        read_metadata: Callable[[dict[str, Any]], DatasetMetadata | None] | None = None,
    ) -> None:
        self.path = path
        self.items_keys = (items_key,) if isinstance(items_key, str) else items_key
        self._parse = parse
        self._read_metadata = read_metadata
        self._lock = Lock()
        self._cache: Loaded[T] | None = None
        self._cache_mtime: float | None = None

    # ------------------------------------------------------------------ lecture

    def load(self) -> Loaded[T]:
        """Renvoie le contenu validé. Lève une TerritorialPulseError si indisponible."""
        try:
            mtime = self.path.stat().st_mtime
        except FileNotFoundError as exc:
            raise DataSourceUnavailableError(
                "Fichier de données introuvable.", {"file": relative_to_repo(self.path)}
            ) from exc

        with self._lock:
            if self._cache is not None and self._cache_mtime == mtime:
                return self._cache
            loaded = self._read()
            self._cache, self._cache_mtime = loaded, mtime
            return loaded

    def _read(self) -> Loaded[T]:
        file_label = relative_to_repo(self.path)
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise InvalidDataFileError(
                "Le fichier n'est pas un JSON valide.",
                {"file": file_label, "line": exc.lineno, "column": exc.colno},
            ) from exc

        items_key = next(
            (k for k in self.items_keys if isinstance(payload, dict) and isinstance(payload.get(k), list)), None
        )
        extras: dict[str, Any] = {}
        if isinstance(payload, list):
            metadata, items = DatasetMetadata(), payload
        elif items_key is not None:
            custom = self._read_metadata(payload) if self._read_metadata else None
            metadata = custom or DatasetMetadata.model_validate(payload.get("metadata") or {})
            items = payload[items_key]
            extras = {k: v for k, v in payload.items() if k not in (items_key, "metadata")}
        else:
            found = sorted(payload.keys()) if isinstance(payload, dict) else type(payload).__name__
            expected = " ou ".join(f"« {k} »" for k in self.items_keys)
            raise InvalidDataFileError(
                f"Structure inattendue : une liste ou un objet avec la clé {expected} est attendu.",
                {"file": file_label, "found": found},
            )

        return Loaded(
            metadata=metadata,
            nature=detect_nature(self.path, metadata),
            content=self._parse(items),
            extras=extras,
        )

    # ------------------------------------------------------------------ statut

    def status(self) -> SourceStatus:
        """État de la source. Ne lève jamais d'exception : sert au bloc `meta` et à /api/health."""
        file_label = relative_to_repo(self.path)
        try:
            loaded = self.load()
        except TerritorialPulseError as exc:
            return SourceStatus(available=False, file=file_label, error=f"{exc.code}: {exc.message}")
        return SourceStatus(
            available=True,
            nature=loaded.nature,
            is_mock=loaded.metadata.is_mock,
            warning=loaded.metadata.warning,
            generated_at=loaded.metadata.generated_at,
            file=file_label,
        )
