"""Contrat B — résultats Analytics (produits par la Personne 2).

Miroir du format défini dans le plan de réalisation (section 5.B) :
territory_id, pulse_score, scores, trend, recommendations.

Le backend ne calcule AUCUN de ces champs. Il les valide et les sert tels quels.

STATUT : PROVISOIRE.
- Les champs proposés mais non validés par l'équipe (`signal`, `evidence`, `year`
  dans le résultat ou dans une recommandation) ne sont PAS déclarés ici.
  Grâce à `extra="allow"`, s'ils apparaissent, ils sont transmis tels quels au
  frontend sans être ni renommés ni interprétés.
- `trend.direction` et `priority` restent des chaînes libres tant que leurs valeurs
  possibles ne sont pas fixées avec la Personne 2. Le plan ne montre que
  « improving » et « high ».
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Trend(BaseModel):
    model_config = ConfigDict(extra="allow")

    direction: str | None = Field(
        default=None, description="Sens de l'évolution, ex. « improving ». Valeurs à confirmer avec la Personne 2."
    )
    variation: float | None = Field(
        default=None, description="Variation du score sur la dernière période disponible."
    )


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str = Field(min_length=1)
    priority: str | None = Field(default=None, description="Ex. « high ». Valeurs à confirmer avec la Personne 2.")
    reason: str | None = Field(default=None, description="Justification lisible de la recommandation.")
    actions: list[str] = Field(default_factory=list, description="Pistes d'action à étudier.")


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
