"""Limites géographiques des territoires.

Ordre de recherche :
1. BOUNDARIES_PATH, s'il est défini ;
2. l'extraction de la Personne 1, `python -m data_pipeline.scripts.extract_boundaries`
   (geoBoundaries ADM2, CC BY 4.0), déposée dans data/raw/ qui n'est pas versionné ;
3. les limites de référence versionnées (OpenStreetMap via morocco-map, ODbL), construites
   par backend/scripts/build_reference_boundaries.py et contrôlées (villes, communes HCP).

Le fichier retenu est lu tel quel : aucun polygone n'est créé ni modifié. Son bloc
`metadata` (source, licence, avertissement) est transmis au frontend, qui l'affiche.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from core.config import (
    BOUNDARIES_GLOB,
    REFERENCE_BOUNDARIES_PATH,
    REPO_ROOT,
    get_settings,
)
from core.errors import InvalidDataFileError, TerritorialPulseError
from services.json_source import JsonSource, relative_to_repo

EXTRACTION_COMMAND = "python -m data_pipeline.scripts.extract_boundaries"


def parse_features(items: list[Any]) -> list[dict[str, Any]]:
    """Vérifie que chaque entité est un polygone rattaché à un `territory_id`."""
    problems: list[int] = []
    for index, feature in enumerate(items):
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        properties = feature.get("properties") if isinstance(feature, dict) else None
        if (
            not isinstance(geometry, dict)
            or geometry.get("type") not in ("Polygon", "MultiPolygon")
            or not isinstance(properties, dict)
            or not properties.get("territory_id")
        ):
            problems.append(index)
    if problems:
        raise InvalidDataFileError(
            "Entités sans polygone ou sans territory_id dans le fichier des limites.", {"features": problems[:10]}
        )
    return items


def latest_boundaries_file() -> Path | None:
    candidates = sorted(REPO_ROOT.glob(BOUNDARIES_GLOB))
    return candidates[-1] if candidates else None


def parse_context(block: Any) -> dict[str, Any] | None:
    """Provinces voisines (bloc `context` facultatif) : polygones seulement, sinon ignoré."""
    if not isinstance(block, dict) or not isinstance(block.get("features"), list):
        return None
    features = [
        f for f in block["features"]
        if isinstance(f, dict) and isinstance(f.get("geometry"), dict)
        and f["geometry"].get("type") in ("Polygon", "MultiPolygon")
    ]
    return {"type": "FeatureCollection", "features": features} if features else None


class GeoService:
    def __init__(self, path: Path | None, reference: Path | None = None) -> None:
        """`path` impose un fichier ; sinon extraction de la Personne 1, puis `reference`."""
        self._explicit_path = path
        self._reference = reference
        self._sources: dict[Path, JsonSource[list[dict[str, Any]]]] = {}

    def _path(self) -> Path | None:
        if self._explicit_path is not None:
            return self._explicit_path
        pipeline = latest_boundaries_file()
        if pipeline is not None:
            return pipeline
        return self._reference if self._reference is not None and self._reference.exists() else None

    def boundaries(self) -> dict[str, Any]:
        """Résultat prêt à servir : disponible ou non, avec la raison."""
        path = self._path()
        if path is None or not path.exists():
            return {
                "available": False,
                "reason": (
                    "Les limites des territoires n'ont pas encore été produites sur cette machine. "
                    f"Lancer « {EXTRACTION_COMMAND} » depuis la racine du dépôt."
                ),
            }
        source = self._sources.setdefault(path, JsonSource(path, "features", parse_features))
        try:
            loaded = source.load()
        except TerritorialPulseError as exc:
            return {"available": False, "file": relative_to_repo(path), "reason": f"{exc.code}: {exc.message}"}
        return {
            "available": True,
            "file": relative_to_repo(path),
            "origin": "reference" if path == self._reference else "pipeline",
            "source": loaded.metadata.model_dump(exclude_none=True),
            "geojson": {"type": "FeatureCollection", "features": loaded.content},
            "context": parse_context(loaded.extras.get("context")),
            "territory_ids": {f["properties"]["territory_id"] for f in loaded.content},
        }


@lru_cache(maxsize=1)
def get_geo_service() -> GeoService:
    return GeoService(get_settings().boundaries_path, REPO_ROOT / REFERENCE_BOUNDARIES_PATH)
