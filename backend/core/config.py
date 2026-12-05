"""Configuration centralisée du backend Territorial Pulse.

Toutes les valeurs viennent de variables d'environnement, avec des valeurs par
défaut qui pointent vers les fixtures fictives de développement.

Choix des fichiers (variable DATA_SOURCE) :
- auto (défaut) : les livrables réels si ceux de la Personne 1 (données) ET de la
  Personne 2 (résultats du moteur) sont présents dans le dépôt, sinon les fixtures
  fictives. Les deux sont choisis ensemble pour ne jamais mélanger sans le vouloir
  des données réelles et des analyses fictives ;
- real : toujours les livrables réels ;
- dev  : toujours les fixtures fictives de développement.
TERRITORIAL_DATA_PATH et ANALYTICS_RESULTS_PATH, s'ils sont définis, priment.

Les chemins relatifs sont résolus depuis la racine du dépôt, quel que soit le
dossier depuis lequel le serveur est lancé.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

# backend/core/config.py -> parents[2] = racine du dépôt
REPO_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_TERRITORIAL_DATA_PATH = "backend/fixtures/dev_territorial_data.json"
DEFAULT_ANALYTICS_RESULTS_PATH = "backend/fixtures/dev_analytics_results.json"
# Livrables réels : données de la Personne 1, résultats du moteur de la Personne 2.
REAL_TERRITORIAL_DATA_PATH = "data/processed/territorial_data.json"
REAL_ANALYTICS_RESULTS_PATH = "outputs/analytics.json"
# Limites des territoires produites par la Personne 1
# (python -m data_pipeline.scripts.extract_boundaries) ; le plus récent est utilisé.
BOUNDARIES_GLOB = "data/raw/GEOBOUNDARIES-MAR-ADM2__limites-provinces__*.geojson"
# Limites de référence versionnées (OpenStreetMap via morocco-map, ODbL), utilisées quand
# l'extraction de la Personne 1 n'a pas été lancée sur la machine.
# Construites par backend/scripts/build_reference_boundaries.py.
REFERENCE_BOUNDARIES_PATH = "backend/reference/geo/tta_provinces.geojson"
DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def _resolve(path_value: str) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else (REPO_ROOT / path).resolve()


@dataclass(frozen=True)
class Settings:
    """Paramètres d'exécution. Immuables une fois chargés."""

    territorial_data_path: Path
    """Fichier JSON des données territoriales (Personne 1, ou fixture de dev)."""

    analytics_results_path: Path
    """Fichier JSON des résultats Analytics (Personne 2, ou fixture de dev)."""

    boundaries_path: Path | None = None
    """GeoJSON des limites (BOUNDARIES_PATH) ; None = recherche du plus récent fichier de la Personne 1."""

    cors_origins: list[str] = field(default_factory=list)
    app_name: str = "Territorial Pulse API"
    api_prefix: str = "/api"


def default_paths(source: str = "auto") -> tuple[str, str]:
    """Couple (données, résultats) par défaut selon DATA_SOURCE."""
    real = (REAL_TERRITORIAL_DATA_PATH, REAL_ANALYTICS_RESULTS_PATH)
    dev = (DEFAULT_TERRITORIAL_DATA_PATH, DEFAULT_ANALYTICS_RESULTS_PATH)
    if source == "real":
        return real
    if source == "dev":
        return dev
    return real if all((REPO_ROOT / path).exists() for path in real) else dev


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Charge la configuration une seule fois par processus."""
    data_default, analytics_default = default_paths(os.getenv("DATA_SOURCE", "auto").strip().lower())
    return Settings(
        territorial_data_path=_resolve(os.getenv("TERRITORIAL_DATA_PATH", data_default)),
        analytics_results_path=_resolve(os.getenv("ANALYTICS_RESULTS_PATH", analytics_default)),
        boundaries_path=_resolve(os.environ["BOUNDARIES_PATH"]) if os.getenv("BOUNDARIES_PATH") else None,
        cors_origins=[
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
            if origin.strip()
        ],
    )
