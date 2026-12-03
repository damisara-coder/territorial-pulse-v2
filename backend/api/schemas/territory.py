"""Contrat A — données territoriales (produites par la Personne 1).

Miroir du contrat officiel de la Personne 1 : docs/api_contract.md, version 0.3.0,
section 3 (« Format JSON — data/processed/territorial_data.json »).

Le backend valide ces enregistrements mais ne les modifie jamais :
- les valeurs sont servies telles quelles (un entier reste un entier) ;
- une valeur manquante reste un `null` explicite ;
- `extra="allow"` : un champ ajouté plus tard par la Personne 1 est transmis tel quel.

Compatibilité : `admin_code` et `indicator_years` font partie du contrat v0.3.0. Ils
restent optionnels à la lecture pour qu'un fichier plus ancien soit encore lisible.
Dans ce cas, le millésime de chaque indicateur est inconnu et le frontend l'indique,
au lieu de supposer qu'il s'agit de l'année de référence.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# int avant float : un entier du fichier source reste un entier dans la réponse.
IndicatorValue = int | float | None


class DatasetMetadata(BaseModel):
    """Bloc `metadata` d'un fichier de données ou de résultats.

    `is_mock` est obligatoire pour les fichiers de data/mock/ (contrat §6).
    S'il est absent, le backend considère la nature des données comme « non déclarée »
    et ne les présente jamais comme réelles.
    """

    model_config = ConfigDict(extra="allow")

    is_mock: bool | None = None
    warning: str | None = None
    generated_at: str | None = None
    producer: str | None = None


class TerritorialRecord(BaseModel):
    """Un territoire pour une année de référence (contrat v0.3.0, §3.1)."""

    model_config = ConfigDict(extra="allow")

    territory_id: str = Field(min_length=1, description="Identifiant unique et stable, ex. TNG-01.")
    region: str = Field(min_length=1, description="Nom de la région.")
    territory_name: str = Field(min_length=1, description="Nom d'affichage du territoire.")
    admin_code: str | None = Field(
        default=None,
        description="Code administratif officiel. `null` tant qu'aucun code officiel n'existe (contrat §1.1).",
    )
    year: int = Field(
        ge=1900, le=2100, description="Année de référence du millésime, pas forcément l'année de chaque valeur."
    )
    indicators: dict[str, IndicatorValue] = Field(
        description="Valeurs des indicateurs. `null` = non mesuré, jamais zéro."
    )
    sources: dict[str, str | None] = Field(
        default_factory=dict,
        description=(
            "`source_id` de chaque indicateur (catalogue data/processed/sources_catalog.json). "
            "`null` si non mesuré."
        ),
    )
    indicator_years: dict[str, int | None] = Field(
        default_factory=dict,
        description=(
            "Année réelle de chaque valeur (contrat §3, décision 1). Peut différer de `year` : "
            "elle doit alors être affichée à côté de la valeur. `null` si non mesuré."
        ),
    )
