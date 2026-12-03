"""Where to invest first: priority index = need + risk of deterioration + population concerned."""
from __future__ import annotations

import numpy as np
import pandas as pd

from analytics.core.scoring import PulseModel

PRIORITY_WEIGHTS = {"need": 0.5, "momentum_risk": 0.3, "population": 0.2}


def investment_priority(model: PulseModel, panel: pd.DataFrame) -> list[dict]:
    """Priority index (0-100) = 0.5·besoin + 0.3·risque de dégradation + 0.2·population concernée.
    besoin = 100 − TPI ; risque = baisse du TPI sur 12 mois (0 à 15 pts → 0 à 100) ;
    population = part relative (log) pour tenir compte du nombre d'habitants touchés."""
    s = model.scores
    last = model.latest_date
    now = s[s["date"] == last].set_index("territory_id")
    prev = s[s["date"] == last - pd.DateOffset(months=12)].set_index("territory_id")["pulse_score"]
    d12 = (now["pulse_score"] - prev.reindex(now.index)).fillna(0)
    need = 100 - now["pulse_score"]
    risk = (-d12).clip(0, 15) / 15 * 100
    if "population" in panel.columns:
        pop = panel[panel["date"] == last].set_index("territory_id")["population"].reindex(now.index)
        lp = np.log(pop)
        popscore = (lp - lp.min()) / (lp.max() - lp.min()) * 100 if lp.max() > lp.min() else lp * 0 + 50
    else:
        popscore = need * 0 + 50
    w = PRIORITY_WEIGHTS
    prio = w["need"] * need + w["momentum_risk"] * risk + w["population"] * popscore
    median_tpi = now["pulse_score"].median()
    out = []
    for tid in now.index:
        low, falling = now.loc[tid, "pulse_score"] < median_tpi, d12[tid] < 0
        quadrant = {(True, True): "Urgence", (True, False): "Rattrapage en cours",
                    (False, True): "À surveiller", (False, False): "Moteur à consolider"}[(low, falling)]
        out.append({
            "territory_id": tid,
            "territory_name": now.loc[tid, "territory_name"],
            "priority_index": round(float(prio[tid]), 1),
            "quadrant": quadrant,
            "need": round(float(need[tid]), 1),
            "tpi_change_12m": round(float(d12[tid]), 2),
            "population_score": round(float(popscore[tid]), 1),
        })
    out.sort(key=lambda r: -r["priority_index"])
    for i, r in enumerate(out, 1):
        r["priority_rank"] = i
    return out
