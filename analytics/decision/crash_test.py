"""Geopolitical crash-test: how exposed is each province to shocks from outside?

The TPI measures a territory's current health. This module measures its
immunity: what happens to the TPI if Europe slows down, if remittances from
Moroccans abroad (MRE) fall, if the Sebta border closes, or if public
investment or bank credit is cut.

    Δ indicator(p) = Σ_channel  exposure[p][channel] × shock[channel] × elasticity[channel][indicator]

The indicator changes are then re-scored with the exact TPI arithmetic
(decision.simulator.what_if). Exposures and elasticities below are DOCUMENTED
HYPOTHESES to be calibrated with the sources listed in CHANNELS; they are
deliberately kept explicit and adjustable rather than hidden in a model.
This is a scenario tool (what would happen if…), not a forecast.
"""
from __future__ import annotations

import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from analytics.core.scoring import PulseModel
from analytics.core.textfmt import frnum
from analytics.decision.simulator import what_if

CHANNELS: dict[str, dict] = {
    "eu_demand": {
        "label": "Demande européenne",
        "detail": "Industrie exportatrice, logistique portuaire, agro-export vers l'UE",
        "calibrate_with": "Office des Changes (exportations par destination), rapports Tanger Med, emploi des zones industrielles",
    },
    "eu_tourism": {
        "label": "Tourisme européen",
        "detail": "Arrivées et nuitées des touristes européens",
        "calibrate_with": "Observatoire du tourisme (arrivées par nationalité et par destination)",
    },
    "remittances": {
        "label": "Transferts des MRE",
        "detail": "Revenus de la diaspora (Espagne, Pays-Bas, Belgique, France…) et investissements immobiliers",
        "calibrate_with": "Office des Changes (transferts mensuels), enquêtes HCP sur les MRE par région d'origine",
    },
    "border": {
        "label": "Économie frontalière",
        "detail": "Activité liée au passage de Bab Sebta (commerce, emplois transfrontaliers)",
        "calibrate_with": "Études sur le commerce frontalier ; rupture observée après 2019",
    },
    "public_invest": {
        "label": "Investissement public",
        "detail": "Dépendance aux programmes et chantiers publics (budget de l'État et de la Région)",
        "calibrate_with": "Lois de finances, budget régional, programmes territoriaux",
    },
    "credit": {
        "label": "Crédit bancaire",
        "detail": "Sensibilité de l'activité au coût et au volume du crédit",
        "calibrate_with": "Bank Al-Maghrib (taux directeur, statistiques de crédit et de dépôts par région)",
    },
}

# Exposure of each province to each channel, 0 (none) to 1 (very strong).
# HYPOTHESES for the demo, to be replaced by values calibrated on the sources above.
EXPOSURE: dict[str, dict[str, float]] = {
    "Tanger-Assilah": {"eu_demand": 0.9, "eu_tourism": 0.5, "remittances": 0.3, "border": 0.1, "public_invest": 0.4, "credit": 0.7},
    "Fahs-Anjra": {"eu_demand": 1.0, "eu_tourism": 0.2, "remittances": 0.2, "border": 0.1, "public_invest": 0.6, "credit": 0.4},
    "M'diq-Fnideq": {"eu_demand": 0.2, "eu_tourism": 0.7, "remittances": 0.4, "border": 1.0, "public_invest": 0.5, "credit": 0.3},
    "Tétouan": {"eu_demand": 0.3, "eu_tourism": 0.5, "remittances": 0.5, "border": 0.5, "public_invest": 0.5, "credit": 0.5},
    "Larache": {"eu_demand": 0.5, "eu_tourism": 0.2, "remittances": 0.5, "border": 0.0, "public_invest": 0.4, "credit": 0.4},
    "Al Hoceïma": {"eu_demand": 0.1, "eu_tourism": 0.4, "remittances": 1.0, "border": 0.0, "public_invest": 0.9, "credit": 0.3},
    "Chefchaouen": {"eu_demand": 0.1, "eu_tourism": 0.6, "remittances": 0.4, "border": 0.1, "public_invest": 0.6, "credit": 0.2},
    "Ouezzane": {"eu_demand": 0.05, "eu_tourism": 0.1, "remittances": 0.3, "border": 0.0, "public_invest": 0.7, "credit": 0.2},
}

# Relative change of an indicator per unit of (exposure × shock). Unemployment
# elasticities are negative: a negative shock raises unemployment.
ELASTICITIES: dict[str, dict[str, float]] = {
    "eu_demand": {"job_offers": 0.8, "business_creations": 0.5, "establishment_count": 0.15, "night_lights": 0.3, "unemployment_rate": -0.4},
    "eu_tourism": {"tourist_nights": 1.0, "search_interest": 0.3, "job_offers": 0.2, "establishment_count": 0.05},
    "remittances": {"business_creations": 0.5, "establishment_count": 0.1, "search_interest": 0.4, "night_lights": 0.2, "tourist_nights": 0.3, "unemployment_rate": -0.2},
    "border": {"job_offers": 0.5, "business_creations": 0.4, "establishment_count": 0.3, "unemployment_rate": -0.5, "night_lights": 0.1},
    "public_invest": {"night_lights": 0.3, "job_offers": 0.4, "establishment_count": 0.05, "unemployment_rate": -0.2},
    "credit": {"business_creations": 0.8, "establishment_count": 0.2, "job_offers": 0.3},
}

SCENARIOS: dict[str, dict] = {
    "euro_recession": {
        "label": "Récession en zone euro",
        "story": "La demande européenne recule, les touristes et les transferts des MRE baissent.",
        "shocks": {"eu_demand": -0.25, "eu_tourism": -0.15, "remittances": -0.10},
    },
    "diplomatic_crisis": {
        "label": "Crise diplomatique avec l'Espagne",
        "story": "Frontière fermée, opération Marhaba perturbée, tourisme espagnol en recul (type 2020-2021).",
        "shocks": {"border": -0.8, "eu_tourism": -0.4, "remittances": -0.2},
    },
    "border_closure": {
        "label": "Fermeture durable de Bab Sebta",
        "story": "Fin de l'économie frontalière, sans compensation (type 2019-2022).",
        "shocks": {"border": -1.0},
    },
    "remittance_drop": {
        "label": "Chute des transferts des MRE",
        "story": "Crise de l'emploi en Europe ou changement de règles : les transferts de la diaspora baissent de 30 %.",
        "shocks": {"remittances": -0.30},
    },
    "credit_tightening": {
        "label": "Resserrement du crédit",
        "story": "Hausse du taux directeur de Bank Al-Maghrib et crédit plus rare.",
        "shocks": {"credit": -0.25},
    },
    "budget_cut": {
        "label": "Coupe de l'investissement public",
        "story": "Report de 25 % des programmes publics (contrainte budgétaire).",
        "shocks": {"public_invest": -0.25},
    },
    "nearshoring_2030": {
        "label": "Nearshoring européen et Mondial 2030",
        "story": "Relocalisations industrielles européennes, chantiers et tourisme liés à la Coupe du monde.",
        "shocks": {"eu_demand": 0.20, "eu_tourism": 0.20, "public_invest": 0.25},
        "positive": True,
    },
}


def indicator_changes(name: str, shocks: dict[str, float], exposure=EXPOSURE, elasticities=ELASTICITIES,
                      available: list[str] | None = None) -> dict[str, float]:
    """Translate channel shocks into relative indicator changes for one province."""
    exp = exposure.get(name, {})
    out: dict[str, float] = {}
    for ch, shock in shocks.items():
        for ind, e in elasticities.get(ch, {}).items():
            if available is not None and ind not in available:
                continue
            out[ind] = out.get(ind, 0.0) + exp.get(ch, 0.0) * shock * e
    return {k: max(v, -0.9) for k, v in out.items() if abs(v) > 1e-12}


def run_scenario(model: PulseModel, shocks: dict[str, float], exposure=EXPOSURE, elasticities=ELASTICITIES) -> list[dict]:
    latest = model.latest()
    rows = []
    for _, r in latest.iterrows():
        name = r["territory_name"]
        changes = indicator_changes(name, shocks, exposure, elasticities, model.indicators)
        wi = what_if(model, r["territory_id"], changes)
        contrib = {ch: exposure.get(name, {}).get(ch, 0.0) * abs(s) for ch, s in shocks.items()}
        main = max(contrib, key=contrib.get) if contrib and max(contrib.values()) > 0 else None
        rows.append({
            "territory_id": r["territory_id"],
            "territory_name": name,
            "tpi_before": wi["tpi_before"],
            "tpi_after": wi["tpi_after"],
            "delta": wi["tpi_delta"],
            "main_channel": main,
            "indicator_changes": {k: round(v * 100, 1) for k, v in changes.items()},
            "exposure_known": name in exposure,
        })
    # Rank after the shock among all stressed territories.
    after = sorted(rows, key=lambda x: -x["tpi_after"])
    before = sorted(rows, key=lambda x: -x["tpi_before"])
    for x in rows:
        x["rank_before"] = before.index(x) + 1
        x["rank_after"] = after.index(x) + 1
    return sorted(rows, key=lambda x: x["delta"])


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalnum())


def exposure_from_p1(path: str | Path, base: dict = EXPOSURE) -> tuple[dict, dict]:
    """Replace the 'demande européenne' hypothesis by P1's measured proxy.

    P1 (HCP-CEE-2024) provides, per province, the share of permanent employment in
    industry. It is used as is (already a 0–1 share) as the exposure to European demand.
    It is a proxy: the census of establishments does not say whether they export.
    The other five channels have no provincial data and stay explicit hypotheses."""
    df = pd.read_csv(path)
    by_name = {_norm(r["territory_name"]): float(r["industrial_employment_share"]) for _, r in df.iterrows()
               if pd.notna(r.get("industrial_employment_share"))}
    exposure = {}
    for name, channels in base.items():
        exposure[name] = dict(channels)
        if _norm(name) in by_name:
            exposure[name]["eu_demand"] = round(by_name[_norm(name)], 3)
    calibration = {ch: {"status": "hypothèse", "source": None,
                        "note": "Aucune donnée provinciale publique : valeur d'analyste, à afficher comme telle."}
                   for ch in CHANNELS}
    calibration["eu_demand"] = {"status": "mesuré (proxy)", "source": "HCP-CEE-2024",
                                "note": "Part de l'emploi permanent dans l'industrie. Proxy : le recensement ne dit pas si "
                                        "un établissement exporte."}
    return exposure, calibration


DEFAULT_CALIBRATION = {ch: {"status": "hypothèse", "source": None, "note": "Valeur d'analyste à calibrer."} for ch in CHANNELS}


def stress_test(model: PulseModel, exposure=EXPOSURE, elasticities=ELASTICITIES, scenarios=SCENARIOS,
                calibration: dict | None = None) -> dict:
    results = {k: {"label": s["label"], "story": s["story"], "shocks": s["shocks"], "positive": s.get("positive", False),
                   "territories": run_scenario(model, s["shocks"], exposure, elasticities)}
               for k, s in scenarios.items()}
    adverse = [k for k, s in scenarios.items() if not s.get("positive")]
    latest = model.latest().set_index("territory_id")
    per = {}
    for tid in latest.index:
        losses = {k: next(t["delta"] for t in results[k]["territories"] if t["territory_id"] == tid) for k in adverse}
        worst = min(losses, key=losses.get)
        name = latest.loc[tid, "territory_name"]
        exp = exposure.get(name, {})
        per[tid] = {
            "territory_name": name,
            "mean_loss": round(float(np.mean(list(losses.values()))), 2),
            "worst_scenario": worst,
            "worst_scenario_label": scenarios[worst]["label"],
            "worst_loss": losses[worst],
            "main_exposure": max(exp, key=exp.get) if exp else None,
            "main_exposure_label": CHANNELS[max(exp, key=exp.get)]["label"] if exp else None,
            "losses": losses,
        }
    # Resilience 0-100: 100 = smallest average loss in the region, 0 = largest.
    ml = pd.Series({t: v["mean_loss"] for t, v in per.items()})  # negative numbers
    span = ml.max() - ml.min()
    tpi = latest["pulse_score"]
    for t, v in per.items():
        v["resilience"] = round(float(100 * (ml[t] - ml.min()) / span), 1) if span > 0 else 50.0
    res_median = float(np.median([v["resilience"] for v in per.values()]))
    for t, v in per.items():
        strong, immune = tpi[t] >= tpi.median(), v["resilience"] >= res_median
        v["profile"] = {(True, True): "Fort et résilient", (True, False): "Fort mais exposé",
                        (False, True): "Fragile mais abrité", (False, False): "Double vulnérabilité"}[(bool(strong), bool(immune))]
    most_exposed = min(per, key=lambda t: per[t]["mean_loss"])
    calib = calibration or DEFAULT_CALIBRATION
    main_ch = per[most_exposed]["main_exposure"]
    caveat = "" if calib.get(main_ch, {}).get("status", "").startswith("mesuré") else " ; canal non mesuré, hypothèse d'analyste"
    measured_finding = None
    for ch, info in calib.items():
        if info.get("status", "").startswith("mesuré"):
            top = max(exposure, key=lambda n: exposure[n].get(ch, 0))
            measured_finding = frnum(
                f"Mesuré ({info['source']}) : {top} est le territoire le plus exposé au canal « {CHANNELS[ch]['label']} » "
                f"({exposure[top][ch] * 100:.0f} % de l'emploi permanent dans l'industrie).") if ch == "eu_demand" else None
    return {
        "method": "Δ indicateur = Σ exposition × choc × élasticité, puis recalcul exact du TPI. Élasticités : hypothèses documentées ; "
                  "expositions : voir « calibration » (mesurées quand une donnée provinciale existe, hypothèses sinon).",
        "calibration": calibration or DEFAULT_CALIBRATION,
        "channels": CHANNELS,
        "exposure": exposure,
        "elasticities": elasticities,
        "scenarios": results,
        "territories": per,
        "measured_finding": measured_finding,
        "headline": frnum(
            f"{per[most_exposed]['territory_name']} est le territoire le plus exposé aux chocs extérieurs "
            f"(perte moyenne {per[most_exposed]['mean_loss']:+.1f} pts de TPI, surtout via « {per[most_exposed]['main_exposure_label']} »{caveat})."
        ),
    }
