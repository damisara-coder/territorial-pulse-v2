"""Early-warning alerts: décrochage, multi-indicator deterioration, shocks, acceleration.

Every alert states the rule that fired and the numbers behind it, so a
decision-maker can check it instead of trusting a black box. ``backtest_alerts``
replays the rules over history to show they catch known events (e.g. 2020).
"""
from __future__ import annotations

import pandas as pd

from analytics.core.indicators import COMPONENTS
from analytics.core.scoring import PulseModel
from analytics.core.textfmt import frnum

RULES = {
    "decrochage": "TPI en baisse d'au moins 4 points sur 3 mois ET au moins 3 baisses mensuelles consécutives",
    "declin_structurel": "TPI en baisse d'au moins 8 points sur 12 mois et toujours en baisse sur 3 mois",
    "multi_degradation": "Au moins 3 composantes en baisse de plus de 3 points sur 3 mois",
    "choc": "Variation mensuelle du TPI hors norme (|z robuste| > 3,5 par rapport à l'historique du territoire)",
    "acceleration": "TPI en hausse d'au moins 4 points sur 3 mois",
}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _robust_z(x: pd.Series) -> pd.Series:
    med = x.median()
    mad = (x - med).abs().median() * 1.4826
    return (x - med) / mad if mad and mad > 0 else x * 0


def _features(model: PulseModel) -> pd.DataFrame:
    s = model.scores.sort_values(["territory_id", "date"]).copy()
    g = s.groupby("territory_id")
    s["d1"] = g["pulse_score"].diff()
    s["d3"] = g["pulse_score"].diff(3)
    s["d12"] = g["pulse_score"].diff(12)
    s["z1"] = s.groupby("territory_id")["d1"].transform(_robust_z)
    down = (s["d1"] < 0).astype(int)
    # consecutive monthly declines ending at each row
    s["consec_down"] = down.groupby((down != down.shift()).cumsum()).cumsum() * down
    comp_d3 = pd.DataFrame({c: g[c].diff(3) for c in COMPONENTS})
    s["n_comp_down"] = (comp_d3 < -3).sum(axis=1)
    s["comp_down"] = comp_d3.apply(lambda r: [c for c in COMPONENTS if r[c] < -3], axis=1)
    return s


def _alerts_for_row(r: pd.Series) -> list[dict]:
    out = []
    name = r["territory_name"]
    if pd.notna(r["d3"]) and r["d3"] <= -4 and r["consec_down"] >= 3:
        out.append({
            "type": "decrochage",
            "severity": "high" if r["d3"] <= -8 else "medium",
            "message": f"{name} décroche : TPI {r['d3']:+.1f} pts sur 3 mois, {int(r['consec_down'])} baisses consécutives.",
        })
    elif pd.notna(r["d12"]) and r["d12"] <= -8 and pd.notna(r["d3"]) and r["d3"] < 0:
        out.append({
            "type": "declin_structurel",
            "severity": "high" if r["d12"] <= -12 else "medium",
            "message": f"{name} : déclin de fond, TPI {r['d12']:+.1f} pts sur 12 mois et {r['d3']:+.1f} pts sur 3 mois.",
        })
    if r["n_comp_down"] >= 3:
        labels = ", ".join(COMPONENTS[c]["label"] for c in r["comp_down"])
        out.append({
            "type": "multi_degradation",
            "severity": "high" if r["n_comp_down"] >= 4 else "medium",
            "message": f"{name} : dégradation simultanée de {int(r['n_comp_down'])} composantes ({labels}).",
        })
    if pd.notna(r["z1"]) and abs(r["z1"]) > 3.5:
        out.append({
            "type": "choc",
            "severity": "high" if r["d1"] < 0 else "low",
            "message": f"{name} : variation mensuelle inhabituelle du TPI ({r['d1']:+.1f} pts, z = {r['z1']:.1f}).",
        })
    if pd.notna(r["d3"]) and r["d3"] >= 4:
        out.append({
            "type": "acceleration",
            "severity": "low",
            "message": f"{name} accélère : TPI {r['d3']:+.1f} pts sur 3 mois — facteurs à étudier pour les répliquer.",
        })
    for a in out:
        a["message"] = frnum(a["message"])
        a.update({
            "territory_id": r["territory_id"],
            "territory_name": name,
            "date": r["date"].strftime("%Y-%m-%d"),
            "rule": RULES[a["type"]],
            "evidence": {
                "tpi": round(float(r["pulse_score"]), 1),
                "tpi_change_3m": None if pd.isna(r["d3"]) else round(float(r["d3"]), 2),
                "tpi_change_12m": None if pd.isna(r["d12"]) else round(float(r["d12"]), 2),
                "consecutive_declines": int(r["consec_down"]),
                "components_declining": list(r["comp_down"]),
            },
        })
    return out


def current_alerts(model: PulseModel) -> list[dict]:
    f = _features(model)
    latest = f[f["date"] == f["date"].max()]
    alerts = [a for _, r in latest.iterrows() for a in _alerts_for_row(r)]
    return sorted(alerts, key=lambda a: (SEVERITY_ORDER[a["severity"]], a["territory_name"]))


def backtest_alerts(model: PulseModel) -> dict:
    """Replay rules on every month: when did the system raise negative alerts?
    Used to prove that known shocks (e.g. spring 2020) would have been caught."""
    f = _features(model)
    hist = [a for _, r in f.iterrows() for a in _alerts_for_row(r) if a["type"] != "acceleration"]
    by_month = pd.Series([a["date"] for a in hist]).value_counts().sort_index()
    return {
        "n_alerts": len(hist),
        "alerts_per_month": {k: int(v) for k, v in by_month.items()},
        "first_alert_after_2020_02": next((d for d in by_month.index if d >= "2020-03-01"), None),
        "peak_month": by_month.idxmax() if len(by_month) else None,
    }
