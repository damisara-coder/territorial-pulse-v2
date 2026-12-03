"""'Et si ?' simulator and inverse simulator (goal seek).

what_if:   +10 % de nuitées à Chefchaouen → quel TPI, quel rang ?
goal_seek: de combien faut-il améliorer un indicateur pour atteindre un TPI cible ?

Mechanical simulation: it re-scores a hypothetical value with the same
bounds and weights as the index. It shows the arithmetic sensitivity of the
index, not a causal economic forecast.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analytics.core.indicators import COMPONENTS, INDICATORS
from analytics.core.scoring import PulseModel


def _shift(key: str, t: float, pct: float) -> float:
    if INDICATORS[key].log:  # log1p(v·(1+p)) ≈ log1p(v) + log(1+p) for v ≫ 1
        return t + np.log1p(pct)
    return t * (1 + pct)


def _rescored_row(model: PulseModel, row: pd.Series, changes: dict[str, float]) -> pd.Series:
    row = row.copy()
    for key, pct in changes.items():
        if key not in model.indicators or pd.isna(row.get(f"t_{key}")):
            continue
        row[f"s_{key}"] = model.rescore(key, _shift(key, row[f"t_{key}"], pct))
    for comp in COMPONENTS:
        cols = [f"s_{k}" for k in model.indicators if INDICATORS[k].component == comp]
        vals = [row[c] for c in cols if pd.notna(row[c])]
        row[comp] = float(np.mean(vals)) if vals else np.nan
    tpi, _ = model.pulse(row.to_frame().T, model.weights)
    row["pulse_score"] = float(tpi.iloc[0])
    return row


def what_if(model: PulseModel, territory_id: str, changes: dict[str, float]) -> dict:
    """changes: {indicator_key: relative change}, e.g. {"tourist_nights": 0.10}."""
    unknown = [k for k in changes if k not in INDICATORS]
    if unknown:
        raise KeyError(f"Indicateurs inconnus : {unknown}")
    latest = model.latest().set_index("territory_id")
    before = latest.loc[territory_id]
    after = _rescored_row(model, before, changes)
    others = latest.drop(index=territory_id)["pulse_score"]
    rank_before = int((others > before["pulse_score"]).sum() + 1)
    rank_after = int((others > after["pulse_score"]).sum() + 1)
    return {
        "territory_id": territory_id,
        "territory_name": before["territory_name"],
        "changes": changes,
        "tpi_before": round(float(before["pulse_score"]), 1),
        "tpi_after": round(float(after["pulse_score"]), 1),
        "tpi_delta": round(float(after["pulse_score"] - before["pulse_score"]), 2),
        "rank_before": rank_before,
        "rank_after": rank_after,
        "components_after": {c: round(float(after[c]), 1) for c in COMPONENTS if pd.notna(after[c])},
        "note": "Simulation mécanique de l'indice (pas une prévision causale).",
    }


def goal_seek(model: PulseModel, territory_id: str, key: str, target_tpi: float,
              lo: float = -0.9, hi: float = 5.0, tol: float = 1e-3) -> dict:
    """Smallest relative change of one indicator that brings the TPI to target_tpi."""
    direction = INDICATORS[key].direction
    f = lambda p: what_if(model, territory_id, {key: p})["tpi_after"]  # noqa: E731
    current = f(0.0)
    a, b = (0.0, hi) if (target_tpi > current) == (direction > 0) else (0.0, lo)
    if (f(b) - target_tpi) * (current - target_tpi) > 0:
        return {"reachable": False, "territory_id": territory_id, "indicator": key, "target_tpi": target_tpi,
                "current_tpi": current, "best_reachable_tpi": f(b),
                "message": f"Un seul levier ({INDICATORS[key].label}) ne suffit pas pour atteindre {target_tpi}."}
    for _ in range(60):
        mid = (a + b) / 2
        if (f(mid) - target_tpi) * (current - target_tpi) > 0:
            a = mid
        else:
            b = mid
        if abs(b - a) < tol:
            break
    return {"reachable": True, "territory_id": territory_id, "indicator": key, "target_tpi": target_tpi,
            "current_tpi": current, "required_change_pct": round(b * 100, 1),
            "message": f"Il faudrait une variation de {b * 100:+.0f} % de « {INDICATORS[key].label} » pour atteindre un TPI de {target_tpi:.0f}."}
