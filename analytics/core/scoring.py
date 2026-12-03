"""Territorial Pulse Index (TPI): indicator scores → component scores → 0-100 index.

TPI = Σ w_c · S_c / Σ w_c  over the components available for that row.
``coverage`` = Σ w_c of available components (1.0 = every component present),
so the frontend can show how much of the index rests on real data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analytics.core.indicators import COMPONENTS, EXPERT_WEIGHTS, INDICATORS
from analytics.core.normalization import (
    Bounds,
    fit_bounds,
    minmax_score,
    transform_indicator,
)

MIN_COVERAGE = 0.6  # share of the total weight that must rest on real data for a "reliable" TPI
MIN_INDICATOR_COVERAGE = 0.5  # an indicator measured in fewer territories cannot be compared, it is excluded


def _normalise_weights(w: dict[str, float]) -> dict[str, float]:
    w = {k: max(float(v), 0.0) for k, v in w.items() if k in COMPONENTS}
    total = sum(w.values())
    if total <= 0:
        raise ValueError("Les poids doivent avoir une somme positive.")
    return {k: v / total for k, v in w.items()}


class PulseModel:
    """Fit once on a panel, then read scores, re-weight or re-score hypotheticals."""

    def __init__(self, weights: dict[str, float] | None = None, ffill_limit: int = 3):
        self.weights = _normalise_weights(weights or EXPERT_WEIGHTS)
        self.ffill_limit = ffill_limit
        self.bounds: dict[str, Bounds] = {}
        self.indicators: list[str] = []

    # ------------------------------------------------------------------ fit
    def fit(self, panel: pd.DataFrame) -> "PulseModel":
        self.panel = panel
        n_terr = panel["territory_id"].nunique()
        self.excluded: dict[str, str] = {}
        self.indicators = []
        for k in INDICATORS:
            if k not in panel.columns or not panel[k].notna().any():
                continue
            measured = panel.groupby("territory_id")[k].apply(lambda s: s.notna().any()).sum()
            if measured / n_terr < MIN_INDICATOR_COVERAGE:
                self.excluded[k] = (f"{int(measured)}/{n_terr} territoires renseignés : non comparable, "
                                    f"exclu de l'indice (seuil {MIN_INDICATOR_COVERAGE:.0%}).")
                continue
            self.indicators.append(k)
        out = panel[["territory_id", "territory_name", "region", "date"]].copy()
        for key in self.indicators:
            ind = INDICATORS[key]
            x = transform_indicator(panel, key)
            self.bounds[key] = fit_bounds(x)
            # Latest official figures are not yet published: carry the last known
            # value forward (at most ffill_limit months) and flag it as stale.
            filled = x.groupby(panel["territory_id"]).ffill(limit=self.ffill_limit)
            out[f"stale_{key}"] = x.isna() & filled.notna()
            out[f"t_{key}"] = filled
            out[f"s_{key}"] = minmax_score(filled, self.bounds[key], ind.direction)
        for comp in COMPONENTS:
            cols = [f"s_{k}" for k in self.indicators if INDICATORS[k].component == comp]
            out[comp] = out[cols].mean(axis=1, skipna=True) if cols else np.nan
        self.scores = out
        self._apply_weights(self.weights)
        return self

    def _apply_weights(self, weights: dict[str, float]) -> None:
        self.weights = _normalise_weights(weights)
        self.scores["pulse_score"], self.scores["coverage"] = self.pulse(self.scores, self.weights)

    @staticmethod
    def pulse(comp_frame: pd.DataFrame, weights: dict[str, float]) -> tuple[pd.Series, pd.Series]:
        comps = list(weights)
        values = comp_frame[comps].to_numpy(dtype=float)
        w = np.array([weights[c] for c in comps])
        present = ~np.isnan(values)
        wsum = (present * w).sum(axis=1)
        num = np.nansum(values * w, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            tpi = np.where(wsum > 0, num / wsum, np.nan)
        return pd.Series(tpi, index=comp_frame.index), pd.Series(wsum, index=comp_frame.index)

    def reweight(self, weights: dict[str, float]) -> "PulseModel":
        self._apply_weights(weights)
        return self

    # ------------------------------------------------------------- reading
    @property
    def latest_date(self) -> pd.Timestamp:
        return self.scores["date"].max()

    def latest(self) -> pd.DataFrame:
        return self.scores[self.scores["date"] == self.latest_date].copy()

    def rescore(self, key: str, transformed_value: float) -> float:
        """Score a (possibly hypothetical) transformed value with the fitted bounds."""
        return float(minmax_score(transformed_value, self.bounds[key], INDICATORS[key].direction))
