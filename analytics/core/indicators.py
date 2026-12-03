"""Indicator registry: the single place where each indicator's meaning is defined.

Every analytic step (normalisation, scoring, alerts, recommendations) reads
this registry, so adding or re-weighting an indicator never requires touching
the other modules.
"""
from __future__ import annotations

from dataclasses import dataclass

KEY_COLUMNS = ["territory_id", "territory_name", "region", "date"]


@dataclass(frozen=True)
class Indicator:
    key: str
    label: str
    component: str
    direction: int  # +1: a high value is favourable, -1: a high value is unfavourable
    source: str
    kind: str  # "official" or "alternative"
    publication_lag_months: int
    per_capita: bool = False  # divide by population (per 10,000 inhabitants)
    log: bool = False  # log-transform skewed distributions before normalising
    seasonal: bool = False  # remove month-of-year seasonality before scoring
    smooth: int = 1  # rolling mean window (months) for noisy small counts
    look_at: str = "level"  # "level" or "evolution": what the decision-maker should read
    interpretation: str = ""
    limits: str = ""


INDICATORS: dict[str, Indicator] = {
    i.key: i
    for i in [
        Indicator(
            key="unemployment_rate",
            label="Taux de chômage (%)",
            component="employment",
            direction=-1,
            source="HCP",
            kind="official",
            publication_lag_months=3,
            look_at="level",
            interpretation="Fragilité du marché du travail : un taux élevé est défavorable.",
            limits="Deux mesures officielles qui diffèrent par construction : le recensement RGPH (provincial, 2024) "
                   "et l'enquête EMO (régionale, trimestrielle). Toujours nommer la mesure affichée.",
        ),
        Indicator(
            key="job_offers",
            label="Offres d'emploi en ligne (/10k hab.)",
            component="employment",
            direction=+1,
            source="Scraping agrégé d'offres d'emploi",
            kind="alternative",
            publication_lag_months=0,
            per_capita=True,
            smooth=3,
            log=True,
            look_at="evolution",
            interpretation="Demande de travail des entreprises : signal avancé de l'emploi.",
            limits="Biais vers les emplois qualifiés et urbains ; l'informel n'apparaît pas.",
        ),
        Indicator(
            key="business_creations",
            label="Créations d'entreprises (/10k hab.)",
            component="business",
            direction=+1,
            source="OMPIC",
            kind="official",
            publication_lag_months=2,
            per_capita=True,
            smooth=3,
            look_at="evolution",
            interpretation="Dynamisme entrepreneurial.",
            limits="Les créations ne disent rien de la survie des entreprises ; effets de régularisation administrative.",
        ),
        Indicator(
            key="establishment_count",
            label="Établissements à but lucratif (/10k hab.)",
            component="business",
            direction=+1,
            source="HCP-CEE-2024",
            kind="official",
            publication_lag_months=12,
            per_capita=True,
            look_at="level",
            interpretation="Densité du tissu économique marchand (un stock, pas un flux).",
            limits="Établissements à but lucratif uniquement (exclut le public) ; un stock évolue lentement "
                   "et ne dit rien de la dynamique récente.",
        ),
        Indicator(
            key="tourist_nights",
            label="Nuitées touristiques (/10k hab.)",
            component="tourism",
            direction=+1,
            source="Observatoire du tourisme",
            kind="official",
            publication_lag_months=2,
            per_capita=True,
            log=True,
            seasonal=True,
            look_at="evolution",
            interpretation="Attractivité et activité des services.",
            limits="Hébergements classés uniquement ; publié par destination touristique et non par province ; "
                   "très saisonnier ; sous-estime les zones rurales.",
        ),
        Indicator(
            key="night_lights",
            label="Luminosité nocturne (nW/cm²/sr)",
            component="night_lights",
            direction=+1,
            source="NASA VIIRS Black Marble",
            kind="alternative",
            publication_lag_months=1,
            log=True,
            seasonal=True,
            look_at="evolution",
            interpretation="Signal indirect d'activité humaine et d'urbanisation.",
            limits="Saturation en centre urbain, faible sensibilité en zone rurale/agricole, nuages et lune.",
        ),
        Indicator(
            key="search_interest",
            label="Intérêt de recherche Google (0-100)",
            component="web",
            direction=+1,
            source="Google Trends",
            kind="alternative",
            publication_lag_months=0,
            seasonal=True,
            look_at="evolution",
            interpretation="Intérêt pour logement, recrutement, hôtellerie : signal de demande.",
            limits="Indice relatif (pas un volume) ; échantillonnage Google ; ne mesure pas une transaction.",
        ),
    ]
}

COMPONENTS: dict[str, dict] = {
    "employment": {"label": "Emploi", "letter": "E"},
    "business": {"label": "Dynamisme entrepreneurial", "letter": "B"},
    "tourism": {"label": "Activité touristique", "letter": "T"},
    "night_lights": {"label": "Luminosité nocturne", "letter": "L"},
    "web": {"label": "Signaux web", "letter": "G"},
}

# PulseScore = 0.30E + 0.25B + 0.20T + 0.15L + 0.10G (provisional expert weights,
# tested by sensitivity analysis in models.weighting.weight_sensitivity).
EXPERT_WEIGHTS: dict[str, float] = {
    "employment": 0.30,
    "business": 0.25,
    "tourism": 0.20,
    "night_lights": 0.15,
    "web": 0.10,
}

# Column aliases so Person 1's dataset can be plugged in without renaming by hand.
COLUMN_ALIASES: dict[str, str] = {
    "province_id": "territory_id",
    "province": "territory_name",
    "province_name": "territory_name",
    "month": "date",
    "unemployment": "unemployment_rate",
    "establishments_created": "business_creations",
    "creations": "business_creations",
    "nuitees": "tourist_nights",
    "tourism_activity": "tourist_nights",
    "nightlights": "night_lights",
    "viirs": "night_lights",
    "google_trends": "search_interest",
    "trends": "search_interest",
    "offres_emploi": "job_offers",
}


def indicators_of(component: str) -> list[Indicator]:
    return [i for i in INDICATORS.values() if i.component == component]


def registry_as_dict() -> list[dict]:
    """Serialisable description of every indicator (for docs and the frontend)."""
    return [
        {
            "key": i.key,
            "label": i.label,
            "component": i.component,
            "direction": "positive" if i.direction > 0 else "negative",
            "source": i.source,
            "kind": i.kind,
            "publication_lag_months": i.publication_lag_months,
            "look_at": i.look_at,
            "interpretation": i.interpretation,
            "limits": i.limits,
        }
        for i in INDICATORS.values()
    ]
