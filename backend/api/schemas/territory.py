"""Contrat A — données territoriales (produites par la Personne 1).

Miroir du format défini dans le plan de réalisation (section 5.A) :
territory_id, region, territory_name, year, indicators, sources.

STATUT : PROVISOIRE. Le fichier de référence docs/api_contract.md annoncé par le
README du dépôt n'est pas encore publié. Ce schéma suit le plan PDF et les
indices du README. Il sera aligné dès que le contrat de la Personne 1 sera publié.

Choix de robustesse :
- `extra="allow"` : un champ ajouté par la Personne 1 (ex. `indicator_years`,
  `missing`) est conservé et renvoyé tel quel, jamais supprimé ni renommé.
- `indicators` est un dictionnaire ouvert : ajouter un indicateur ne casse pas l'API.
- Une valeur manquante est un `null` explicite (règle 1 du dépôt : aucune valeur
  inventée, aucune suppression silencieuse).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class DatasetMetadata(BaseModel):
    """Bloc `metadata` d'un fichier de données ou de résultats.

    `is_mock` est obligatoire pour les fichiers de data/mock/ (README de data/mock).
    S'il est absent, le backend considère la nature des données comme « non déclarée »
    et ne les présente jamais comme réelles.
    """

    model_config = ConfigDict(extra="allow")

    is_mock: bool | None = None
    warning: str | None = None
    generated_at: str | None = None
    producer: str | None = None


class TerritorialRecord(BaseModel):
    """Un territoire pour une année donnée (contrat A)."""

    model_config = ConfigDict(extra="allow")

    territory_id: str = Field(min_length=1, description="Identifiant unique et stable, ex. TNG-01.")
    region: str = Field(min_length=1, description="Nom de la région.")
    territory_name: str = Field(min_length=1, description="Nom du territoire (préfecture ou province).")
    year: int = Field(ge=1900, le=2100, description="Année de référence de l'enregistrement.")
    indicators: dict[str, float | None] = Field(
        description="Valeurs numériques des indicateurs. `null` = donnée indisponible."
    )
    sources: dict[str, str | None] = Field(
        default_factory=dict,
        description="Provenance de chaque indicateur (source_id du registre docs/data_sources.md).",
    )
