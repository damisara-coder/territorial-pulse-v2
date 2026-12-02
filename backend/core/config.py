"""Configuration centralisée du backend Territorial Pulse.

Toutes les valeurs viennent de variables d'environnement, avec des valeurs par
défaut qui pointent vers les fixtures fictives de développement.

Passer aux données réelles = changer un chemin de fichier, rien d'autre
(convention du README du dépôt, section « Pour mes coéquipières »).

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

    cors_origins: list[str] = field(default_factory=list)
    app_name: str = "Territorial Pulse API"
    api_prefix: str = "/api"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Charge la configuration une seule fois par processus."""
    return Settings(
        territorial_data_path=_resolve(
            os.getenv("TERRITORIAL_DATA_PATH", DEFAULT_TERRITORIAL_DATA_PATH)
        ),
        analytics_results_path=_resolve(
            os.getenv("ANALYTICS_RESULTS_PATH", DEFAULT_ANALYTICS_RESULTS_PATH)
        ),
        cors_origins=[
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
            if origin.strip()
        ],
    )
