"""Did a policy work? Difference-in-differences with a pre-trend check and placebo inference."""
from __future__ import annotations

import numpy as np
import pandas as pd

from analytics.core.scoring import PulseModel
from analytics.core.textfmt import frnum


def _windows(index: pd.DatetimeIndex, start: pd.Timestamp, pre: int, post: int):
    pre_mask = (index >= start - pd.DateOffset(months=pre)) & (index < start)
    post_mask = (index >= start) & (index < start + pd.DateOffset(months=post))
    return pre_mask, post_mask


def _did(series: pd.DataFrame, treated: list[str], start: pd.Timestamp, pre: int, post: int) -> float:
    pre_mask, post_mask = _windows(series.index, start, pre, post)
    t = series[treated].mean(axis=1)
    c = series.drop(columns=treated).mean(axis=1)
    return float((t[post_mask].mean() - t[pre_mask].mean()) - (c[post_mask].mean() - c[pre_mask].mean()))


def _pre_trend_gap(series: pd.DataFrame, treated: list[str], start: pd.Timestamp, pre: int) -> float:
    """Slope (points/year) of the treated−control gap BEFORE the policy.
    Close to 0 → the parallel-trends assumption is plausible."""
    pre_mask, _ = _windows(series.index, start, pre, 0)
    gap = (series[treated].mean(axis=1) - series.drop(columns=treated).mean(axis=1))[pre_mask].dropna()
    if len(gap) < 3:
        return float("nan")
    return float(np.polyfit(np.arange(len(gap)), gap.to_numpy(), 1)[0] * 12)


def evaluate_policy(model: PulseModel, treated: list[str], start: str, metric: str = "pulse_score",
                    pre_months: int = 12, post_months: int = 24) -> dict:
    """Difference-in-differences with a pre-trend check and placebo (permutation) inference.

    effect = (après − avant)_traités − (après − avant)_témoins.
    The pre-window must avoid other shocks (here: starts after the 2020-21 COVID recovery).
    Placebo: pretend each untreated territory got the policy; the share of
    placebo effects at least as large as the real one is a permutation p-value.
    With 8 territories this is indicative only — said explicitly in the output."""
    start_ts = pd.Timestamp(start)
    wide = model.scores.pivot(index="date", columns="territory_id", values=metric)
    effect = _did(wide, treated, start_ts, pre_months, post_months)
    controls = [c for c in wide.columns if c not in treated]
    placebos = [_did(wide.drop(columns=treated), [c], start_ts, pre_months, post_months) for c in controls]
    p = (1 + sum(abs(x) >= abs(effect) for x in placebos)) / (1 + len(placebos))
    pre_slope = _pre_trend_gap(wide, treated, start_ts, pre_months)
    gap = wide[treated].mean(axis=1) - wide[controls].mean(axis=1)
    pre_gap = gap[(gap.index >= start_ts - pd.DateOffset(months=pre_months)) & (gap.index < start_ts)].mean()
    event = (gap - pre_gap)
    names = model.scores.drop_duplicates("territory_id").set_index("territory_id")["territory_name"]
    return {
        "treated": [names[t] for t in treated],
        "start": start,
        "metric": metric,
        "effect": round(effect, 2),
        "placebo_effects": [round(x, 2) for x in placebos],
        "p_value_permutation": round(p, 3),
        "pre_trend_gap_per_year": round(pre_slope, 2),
        "parallel_trends_plausible": bool(abs(pre_slope) < max(1.0, abs(effect) / 2)),
        "event_study": {d.strftime("%Y-%m-%d"): round(float(v), 2) for d, v in event.items() if pd.notna(v)},
        "reading": frnum(
            f"Après {start}, le {metric} de {', '.join(names[t] for t in treated)} a évolué de {effect:+.1f} pts "
            f"de plus que les territoires témoins (p ≈ {p:.2f}, test placebo sur {len(placebos)} territoires)."
        ),
        "caveat": "Effet associé, pas causal prouvé : suppose des tendances parallèles avant la politique (vérifié par pre_trend_gap_per_year) et l'absence d'autre choc spécifique. Avec 8 territoires, la p-valeur placebo ne peut pas descendre sous 1/8.",
    }
