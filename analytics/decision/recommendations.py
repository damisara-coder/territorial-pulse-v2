"""Explainable recommendation engine.

Each rule = (condition on scores/trends) → (signal, reason with numbers, actions to
STUDY). Recommendations are leads for analysts, never automatic decisions.
Adding a rule = appending one Rule to RULES.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from analytics.core.textfmt import frnum

LOW, HIGH = 40, 65  # score thresholds (0-100 scale)
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


@dataclass
class Rule:
    id: str
    title: str
    priority: str
    condition: Callable[[dict], bool]
    reason: Callable[[dict], str]
    actions: list[str]
    evidence_keys: list[str]
    condition_text: str = ""


def _v(ctx, k):
    return ctx.get(k)


def _lt(ctx, k, t):
    v = ctx.get(k)
    return v is not None and v < t


def _gt(ctx, k, t):
    v = ctx.get(k)
    return v is not None and v > t


RULES: list[Rule] = [
    Rule(
        id="employment_business_low",
        title="Renforcer l'insertion professionnelle et l'accompagnement à la création d'entreprises",
        priority="high",
        condition=lambda c: _lt(c, "employment", LOW) and _lt(c, "business", LOW),
        reason=lambda c: f"Score emploi {c['employment']:.0f}/100 et dynamisme entrepreneurial {c['business']:.0f}/100, tous deux sous le seuil de {LOW}.",
        actions=[
            "Étudier les besoins en compétences des entreprises locales",
            "Évaluer l'accès aux programmes d'accompagnement (Forsa, Intelaka) et au microcrédit",
            "Cibler des formations qualifiantes sur les secteurs qui recrutent dans la région",
        ],
        evidence_keys=["employment", "business"],
        condition_text="SI score emploi < 40 ET score entreprises < 40",
    ),
    Rule(
        id="tourism_potential_underused",
        title="Exploiter un potentiel touristique sous-utilisé",
        priority="medium",
        condition=lambda c: _lt(c, "tourism", LOW) and c.get("tourism_potential", False),
        reason=lambda c: f"Activité touristique faible ({c['tourism']:.0f}/100) alors que le territoire dispose d'atouts identifiés.",
        actions=[
            "Étudier l'offre d'hébergement, l'accessibilité et la promotion",
            "Analyser la saisonnalité et les possibilités d'étalement (tourisme rural, culturel)",
        ],
        evidence_keys=["tourism"],
        condition_text="SI score tourisme < 40 ET atouts touristiques identifiés",
    ),
    Rule(
        id="business_up_unemployment_high",
        title="Réduire l'inadéquation entre compétences demandées et disponibles",
        priority="medium",
        condition=lambda c: _gt(c, "business_change_12m", 3) and _lt(c, "employment", LOW + 5),
        reason=lambda c: f"La création d'entreprises progresse ({c['business_change_12m']:+.0f} pts sur 12 mois) mais l'emploi reste faible ({c['employment']:.0f}/100).",
        actions=[
            "Comparer les offres d'emploi publiées et le profil des demandeurs",
            "Étudier des dispositifs de formation en alternance avec les nouvelles entreprises",
        ],
        evidence_keys=["business_change_12m", "employment"],
        condition_text="SI entreprises +3 pts sur 12 mois ET score emploi < 45",
    ),
    Rule(
        id="multi_degradation",
        title="Analyse approfondie : dégradation de plusieurs indicateurs",
        priority="high",
        condition=lambda c: c.get("n_alerts_negative", 0) > 0,
        reason=lambda c: "Alerte(s) active(s) : " + " ".join(c.get("alert_messages", [])),
        actions=[
            "Mener un diagnostic de terrain avec les acteurs locaux (CRI, chambres de commerce)",
            "Vérifier si la baisse est conjoncturelle (saison, événement) ou structurelle",
            "Suivre l'évolution chaque mois avant tout arbitrage budgétaire",
        ],
        evidence_keys=["tpi_change_3m"],
        condition_text="SI une alerte négative est active (décrochage, déclin, dégradation multiple)",
    ),
    Rule(
        id="lights_vs_official_divergence",
        title="Vérifier une divergence entre signaux satellites et données officielles",
        priority="low",
        condition=lambda c: c.get("night_lights") is not None and c.get("employment") is not None
        and abs(c["night_lights"] - c["employment"]) > 35,
        reason=lambda c: f"Luminosité nocturne ({c['night_lights']:.0f}/100) et emploi ({c['employment']:.0f}/100) divergent fortement.",
        actions=[
            "Contrôler la qualité des données (saturation, zone rurale, chantier ponctuel)",
            "Croiser avec une troisième source avant interprétation",
        ],
        evidence_keys=["night_lights", "employment"],
        condition_text="SI l'écart entre score lumière et score emploi dépasse 35 pts",
    ),
    Rule(
        id="external_exposure",
        title="Réduire la dépendance aux chocs extérieurs",
        priority="medium",
        condition=lambda c: (c.get("stress_worst_loss") or 0) <= -8,
        reason=lambda c: f"Le crash-test « {c['stress_worst_label']} » ferait perdre {c['stress_worst_loss']:+.0f} pts de TPI ; exposition principale : {c['stress_main_exposure']}.",
        actions=[
            "Diversifier les débouchés et les clientèles (marchés africains, tourisme national)",
            "Étudier un dispositif d'amortissement (fonds de stabilisation, reconversion des emplois exposés)",
            "Suivre chaque mois les signaux avancés du canal concerné",
        ],
        evidence_keys=["stress_worst_loss", "stress_main_exposure"],
        condition_text="SI le pire scénario du crash-test fait perdre 8 pts de TPI ou plus",
    ),
    Rule(
        id="high_dynamism",
        title="Identifier les facteurs de réussite reproductibles ailleurs",
        priority="low",
        condition=lambda c: _gt(c, "pulse_score", HIGH) and (c.get("tpi_change_12m") or 0) >= 0,
        reason=lambda c: f"TPI élevé ({c['pulse_score']:.0f}/100) et stable ou en hausse sur 12 mois.",
        actions=[
            "Documenter les leviers (infrastructures, zones d'activité, logistique)",
            "Étudier la diffusion vers les territoires voisins moins dynamiques",
        ],
        evidence_keys=["pulse_score", "tpi_change_12m"],
        condition_text="SI TPI > 65 ET stable ou en hausse sur 12 mois",
    ),
]


def recommend(ctx: dict) -> list[dict]:
    """ctx: flat dict of a territory's latest scores, changes and alerts."""
    recs = []
    for rule in RULES:
        try:
            fired = rule.condition(ctx)
        except (TypeError, KeyError):
            fired = False
        if fired:
            recs.append({
                "id": rule.id,
                "title": rule.title,
                "priority": rule.priority,
                "reason": frnum(rule.reason(ctx)),
                "actions": rule.actions,
                "evidence": {k: (round(ctx[k], 1) if isinstance(ctx.get(k), float) else ctx.get(k)) for k in rule.evidence_keys},
                "rule": rule.condition_text,
                "disclaimer": "Piste à étudier, pas une décision automatique.",
            })
    return sorted(recs, key=lambda r: PRIORITY_ORDER[r["priority"]])
