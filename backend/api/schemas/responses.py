"""Schémas des réponses de l'API (contrat API provisoire de la Personne 3).

Principe : les objets des Personnes 1 et 2 sont imbriqués TELS QUELS
(`indicators`, `sources`, `analytics`). L'API ajoute de l'organisation
(listes, rang, bloc `meta`), jamais de calcul statistique.

Chaque réponse porte un bloc `meta` qui dit d'où viennent les données et si elles
sont fictives. Le frontend s'en sert pour afficher le badge « données fictives ».
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from api.schemas.analytics import AnalyticsResult, Recommendation, Trend
from api.schemas.territory import IndicatorValue, TerritorialRecord

DataNature = Literal["dev_fixture", "mock", "real", "undeclared"]
"""Nature d'un jeu de données, déduite de son bloc `metadata` :

- dev_fixture : données fictives de la Personne 3, pour développer l'interface ;
- mock        : données fictives fournies par l'équipe (data/mock/) ;
- real        : données déclarées réelles (`is_mock: false`) ;
- undeclared  : `is_mock` absent. Jamais présentées comme réelles.
"""

RankMethod = Literal["analytics_rank", "pulse_score_order"]
"""Méthode de classement :
- analytics_rank    : rang calculé par le moteur de la Personne 2 (champ `rank`), repris tel quel ;
- pulse_score_order : à défaut, tri décroissant du pulse_score fourni (aucun calcul)."""


# ---------------------------------------------------------------- meta / statut


class SourceStatus(BaseModel):
    """État d'une source de données consommée par l'API."""

    available: bool = Field(description="Le fichier a été trouvé et validé.")
    nature: DataNature | None = Field(default=None, description="Nature des données (voir DataNature).")
    is_mock: bool | None = Field(default=None, description="Valeur brute de metadata.is_mock.")
    warning: str | None = Field(default=None, description="Avertissement déclaré dans le fichier.")
    generated_at: str | None = Field(default=None, description="Date de production déclarée dans le fichier.")
    file: str = Field(description="Chemin du fichier, relatif à la racine du dépôt.")
    error: str | None = Field(default=None, description="Raison de l'indisponibilité, le cas échéant.")


class Meta(BaseModel):
    territorial_data: SourceStatus
    analytics: SourceStatus
    period: str | None = Field(default=None, description="Période couverte par la réponse, ex. « 2024 ».")
    panel_size: int = Field(ge=0, description="Nombre de territoires du panel sur lequel les scores sont relatifs.")


# ---------------------------------------------------------------- objets partagés


class TerritoryRef(BaseModel):
    territory_id: str
    region: str
    territory_name: str
    admin_code: str | None = None
    year: int | None = None


class RankInfo(BaseModel):
    position: int = Field(ge=1)
    total: int = Field(ge=1)
    method: RankMethod
    rank_interval: list[int] | None = Field(
        default=None, description="Rangs possibles selon la sensibilité aux poids (moteur de la Personne 2)."
    )


# ---------------------------------------------------------------- endpoints


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    territorial_data: SourceStatus
    analytics: SourceStatus
    issues: list[str] = Field(default_factory=list, description="Incohérences détectées entre les sources.")


class RegionItem(BaseModel):
    region: str
    territory_count: int = Field(ge=0)


class RegionsResponse(BaseModel):
    items: list[RegionItem]
    meta: Meta


class TerritorySummary(BaseModel):
    territory_id: str
    region: str
    territory_name: str
    years_available: list[int]
    latest_year: int


class TerritoriesResponse(BaseModel):
    items: list[TerritorySummary]
    meta: Meta


INDICATOR_YEARS_DESCRIPTION = (
    "Année réelle de chaque valeur, copiée du contrat de données. Peut différer de `territory.year`. "
    "Vide si le fichier source ne la fournit pas : le millésime est alors inconnu."
)


class DashboardResponse(BaseModel):
    territory: TerritoryRef
    indicators: dict[str, IndicatorValue]
    sources: dict[str, str | None]
    indicator_years: dict[str, int | None] = Field(default_factory=dict, description=INDICATOR_YEARS_DESCRIPTION)
    analytics: AnalyticsResult | None = Field(
        default=None,
        description="Résultat Analytics tel que fourni, ou null s'il n'existe pas pour ce territoire/cette année.",
    )
    rank: RankInfo | None = None
    meta: Meta


class IndicatorsResponse(BaseModel):
    territory: TerritoryRef
    history: list[TerritorialRecord] = Field(description="Enregistrements du contrat A, triés par année croissante.")
    meta: Meta


class RankingItem(BaseModel):
    position: int = Field(ge=1)
    territory_id: str
    territory_name: str
    region: str
    pulse_score: float
    trend: Trend | None = None
    rank_interval: list[int] | None = None


class RankingResponse(BaseModel):
    year: int | None
    total: int
    method: RankMethod
    items: list[RankingItem]
    unranked: list[TerritoryRef] = Field(
        default_factory=list, description="Territoires du panel sans pulse_score disponible."
    )
    meta: Meta


class CompareItem(BaseModel):
    territory: TerritoryRef
    indicators: dict[str, IndicatorValue]
    sources: dict[str, str | None]
    indicator_years: dict[str, int | None] = Field(default_factory=dict, description=INDICATOR_YEARS_DESCRIPTION)
    analytics: AnalyticsResult | None = None


class CompareResponse(BaseModel):
    year: int | None
    territories: list[CompareItem]
    meta: Meta


class TerritoryRecommendations(BaseModel):
    territory: TerritoryRef
    pulse_score: float | None
    recommendations: list[Recommendation]


class RecommendationsResponse(TerritoryRecommendations):
    """Réponse de GET /api/recommendations/{territory_id}."""

    meta: Meta


class RecommendationsListResponse(BaseModel):
    """Réponse de GET /api/recommendations (endpoint ajouté : tous les territoires)."""

    items: list[TerritoryRecommendations]
    meta: Meta


class AnalyticsSummaryResponse(BaseModel):
    """Blocs globaux du moteur de la Personne 2, transmis tels quels (structure définie par elle).

    `available` vaut false si les résultats ne proviennent pas du moteur (fixture de
    développement) ou sont indisponibles : les autres champs valent alors null.
    """

    available: bool
    engine_meta: dict[str, Any] | None = Field(
        default=None,
        description="Bloc `meta` du moteur : période, mode de données, avis sur l'indice partiel, capacités, qualité.",
    )
    methodology: dict[str, Any] | None = Field(default=None, description="Formule, poids, normalisation, indicateurs.")
    region_summary: dict[str, Any] | None = Field(default=None, description="Synthèse régionale du moteur.")
    typology: dict[str, Any] | None = Field(default=None, description="Profils de territoires calculés par le moteur.")
    stress_test: dict[str, Any] | None = Field(
        default=None,
        description="Crash-test géopolitique : scénarios, canaux, statut mesuré/hypothèse des expositions.",
    )
    meta: Meta


class GeoResponse(BaseModel):
    """Limites des territoires, transmises telles quelles.

    Source : l'extraction geoBoundaries de la Personne 1 si elle existe sur la machine,
    sinon les limites de référence versionnées (OpenStreetMap). `available` ne vaut false
    que si aucun fichier n'est lisible : le frontend affiche alors une grille de remplacement.
    """

    available: bool
    file: str | None = Field(default=None, description="Fichier lu, relatif à la racine du dépôt.")
    origin: Literal["pipeline", "reference"] | None = Field(
        default=None,
        description="pipeline : extraction de la Personne 1 (ou BOUNDARIES_PATH) ; reference : limites versionnées.",
    )
    source: dict[str, Any] | None = Field(
        default=None, description="Bloc `metadata` du GeoJSON : licence, millésime, avertissement, source amont."
    )
    geojson: dict[str, Any] | None = Field(default=None, description="FeatureCollection, polygones non modifiés.")
    context: dict[str, Any] | None = Field(
        default=None, description="Provinces voisines hors périmètre (repère visuel, sans données), si le fichier en fournit."
    )
    unmatched_territory_ids: list[str] = Field(
        default_factory=list, description="Territoires des données sans polygone correspondant."
    )
    reason: str | None = Field(default=None, description="Pourquoi la carte est indisponible.")
    meta: Meta


# ---------------------------------------------------------------- erreurs


class ErrorDetail(BaseModel):
    code: str = Field(description="Code stable, ex. territory_not_found.")
    message: str
    details: dict = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorDetail
