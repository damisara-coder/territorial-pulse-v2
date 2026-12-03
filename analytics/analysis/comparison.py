"""Ranking, trends, territory-vs-territory comparison and lead-lag validation."""
from __future__ import annotations

import numpy as np
import pandas as pd

from analytics.core.indicators import COMPONENTS, INDICATORS
from analytics.core.normalization import transform_indicator
from analytics.core.scoring import PulseModel

TREND_THRESHOLD = 2.0  # TPI points over 3 months below which a move counts as "stable"


def ranking(model: PulseModel, date: pd.Timestamp | None = None) -> pd.DataFrame:
    s = model.scores
    d = date or model.latest_date
    cur = s[s["date"] == d].copy()
    cur["rank"] = cur["pulse_score"].rank(ascending=False, method="min").astype(int)
    regional_mean = cur["pulse_score"].mean()
    cur["gap_to_regional_mean"] = cur["pulse_score"] - regional_mean
    return cur.sort_values("rank")


def trend(model: PulseModel, territory_id: str, date: pd.Timestamp | None = None) -> dict:
    s = model.scores[model.scores["territory_id"] == territory_id].set_index("date")["pulse_score"]
    d = date or model.latest_date
    s = s[s.index <= d]

    def change(months: int) -> float | None:
        past = d - pd.DateOffset(months=months)
        if past not in s.index or pd.isna(s.get(past)):
            return None
        return round(float(s[d] - s[past]), 2)

    v3, v12 = change(3), change(12)
    direction = "stable"
    if v3 is not None and v3 >= TREND_THRESHOLD:
        direction = "improving"
    elif v3 is not None and v3 <= -TREND_THRESHOLD:
        direction = "declining"
    return {"direction": direction, "variation": v3, "variation_12m": v12, "window": "3 mois"}


def compare(model: PulseModel, a: str, b: str) -> dict:
    """Explain the TPI gap between two territories component by component.
    Contribution of a component = w_c · (S_c(a) − S_c(b)): contributions sum to the gap
    when both territories have full coverage."""
    latest = model.latest().set_index("territory_id")
    ra, rb = latest.loc[a], latest.loc[b]
    contrib = {}
    for c, w in model.weights.items():
        if pd.notna(ra[c]) and pd.notna(rb[c]):
            contrib[c] = round(float(w * (ra[c] - rb[c])), 2)
    driver = max(contrib, key=lambda c: abs(contrib[c])) if contrib else None
    return {
        "a": {"territory_id": a, "name": ra["territory_name"], "pulse_score": round(float(ra["pulse_score"]), 1)},
        "b": {"territory_id": b, "name": rb["territory_name"], "pulse_score": round(float(rb["pulse_score"]), 1)},
        "gap": round(float(ra["pulse_score"] - rb["pulse_score"]), 2),
        "components": {c: {"a": round(float(ra[c]), 1), "b": round(float(rb[c]), 1)} for c in COMPONENTS if pd.notna(ra[c]) and pd.notna(rb[c])},
        "contributions": contrib,
        "main_driver": driver,
        "main_driver_label": COMPONENTS[driver]["label"] if driver else None,
    }


def lead_lag(panel: pd.DataFrame, target: str = "unemployment_rate", max_lag: int = 6) -> list[dict]:
    """Do alternative signals move BEFORE the official statistic?

    For each alternative indicator, correlate its 12-month change at t with the
    12-month change of the official target at t + lag (pooled over territories).
    A best lag > 0 means the signal leads the official figure: this is the
    scientific justification for nowcasting. The sign is aligned with the
    target's direction (so a positive correlation always means "agrees")."""
    if target not in panel.columns:
        return []
    tgt = transform_indicator(panel, target) * INDICATORS[target].direction
    tgt_yoy = tgt - tgt.groupby(panel["territory_id"]).shift(12)
    results = []
    for key, ind in INDICATORS.items():
        if ind.kind != "alternative" or key not in panel.columns:
            continue
        x = transform_indicator(panel, key) * ind.direction
        x_yoy = x - x.groupby(panel["territory_id"]).shift(12)
        by_lag = {}
        for lag in range(0, max_lag + 1):
            future_tgt = tgt_yoy.groupby(panel["territory_id"]).shift(-lag)
            pair = pd.concat([x_yoy, future_tgt], axis=1).dropna()
            if len(pair) > 20:
                by_lag[lag] = float(pair.iloc[:, 0].corr(pair.iloc[:, 1]))
        if not by_lag:
            continue
        best = max(by_lag, key=by_lag.get)
        results.append(
            {
                "indicator": key,
                "label": ind.label,
                "best_lag_months": best,
                "correlation_at_best_lag": round(by_lag[best], 3),
                "correlation_same_month": round(by_lag.get(0, np.nan), 3),
                "correlation_by_lag": {k: round(v, 3) for k, v in by_lag.items()},
                "reading": (
                    f"{ind.label.split(' (')[0]} anticipe le {INDICATORS[target].label.split(' (')[0].lower()} officiel de {best} mois (r = {by_lag[best]:.2f})."
                    if best > 0
                    else f"{ind.label.split(' (')[0]} évolue en même temps que le {INDICATORS[target].label.split(' (')[0].lower()} officiel (r = {by_lag[best]:.2f})."
                ),
            }
        )
    return sorted(results, key=lambda r: -r["correlation_at_best_lag"])
