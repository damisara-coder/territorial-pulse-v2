"""Contrat B — résultats Analytics (produits par la Personne 2).

Miroir du format défini dans le plan de réalisation (section 5.B) :
territory_id, pulse_score, scores, trend, recommendations — tel que produit par le
moteur de la Personne 2 (analytics/pipeline/run.py → outputs/analytics.json, bloc
`territories`).

Le backend ne calcule AUCUN de ces champs. Il les valide et les sert tels quels.

Champs : ceux du contrat B, plus les champs réellement produits par le moteur de la
Personne 2 et affichés par l'interface (couverture, fiabilité, rang, intervalle de rang,
typologie, synthèse ; règle, preuves et avertissement des recommandations). Ils sont
optionnels : un résultat qui ne les contient pas reste valide.
Tous les autres champs du moteur (exposition géopolitique, priorité d'investissement,
leviers, etc.) sont transmis tels quels grâce à `extra="allow"`, sans être interprétés.
`trend.direction` (improving | stable | declining) et `priority` (high | medium | low)
restent des chaînes libres : une valeur inattendue est transmise telle quelle.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Trend(BaseModel):
    model_config = ConfigDict(extra="allow")

    direction: str | None = Field(
        default=None, description="Sens de l'évolution, ex. « improving ». Valeurs à confirmer avec la Personne 2."
    )
    variation: float | None = Field(
        default=None, description="Variation du score sur la dernière période disponible. `null` = non calculable."
    )
    variation_12m: float | None = Field(default=None, description="Variation sur 12 mois. `null` = non calculable.")
    window: str | None = Field(default=None, description="Fenêtre de calcul de `variation`, ex. « 3 mois ».")


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str = Field(min_length=1)
    priority: str | None = Field(default=None, description="Ex. « high ». Valeurs à confirmer avec la Personne 2.")
    reason: str | None = Field(default=None, description="Justification lisible de la recommandation.")
    actions: list[str] = Field(default_factory=list, description="Pistes d'action à étudier.")
    id: str | None = Field(default=None, description="Identifiant de la règle déclenchée.")
    rule: str | None = Field(default=None, description="Règle explicite qui a déclenché la recommandation.")
    evidence: dict[str, Any] | list[Any] | None = Field(
        default=None, description="Valeurs qui justifient la recommandation, telles que calculées par le moteur."
    )
    disclaimer: str | None = Field(default=None, description="Avertissement d'usage fourni par le moteur.")


class AnalyticsResult(BaseModel):
    """Résultat Analytics pour un territoire."""

    model_config = ConfigDict(extra="allow")

    territory_id: str = Field(min_length=1)
    pulse_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Score économique territorial, relatif au panel de territoires (0–100).",
    )
    scores: dict[str, float | None] = Field(
        default_factory=dict, description="Sous-scores par dimension (0–100). Clés définies par la Personne 2."
    )
    trend: Trend | None = None
    recommendations: list[Recommendation] = Field(default_factory=list)
    period: str | None = Field(default=None, description="Période des résultats, ex. « 2024-01 ».")
    coverage: float | None = Field(
        default=None, ge=0, le=1, description="Part du poids de l'indice reposant sur des données mesurées (0–1)."
    )
    reliable: bool | None = Field(default=None, description="Couverture suffisante selon le seuil du moteur.")
    rank: int | None = Field(default=None, ge=1, description="Rang calculé par le moteur.")
    rank_interval: list[int] | None = Field(
        default=None, description="Rangs possibles selon l'analyse de sensibilité des poids [min, max]."
    )
    typology: str | None = Field(default=None, description="Profil du territoire (typologie du moteur).")
    narrative: str | None = Field(default=None, description="Synthèse rédigée par le moteur.")
