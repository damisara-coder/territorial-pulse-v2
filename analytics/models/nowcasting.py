"""Nowcasting: estimate the official statistic for months not yet published.

Target: official unemployment rate (HCP), published with a lag of L months.
At month t the last published value is y(t-L). The model predicts the change
    y(t) − y(t−L)  from L-month changes of fresher alternative signals, read over
windows ending at t−ℓ (ℓ from the signal's own publication lag up to MAX_LEAD),
i.e. only information genuinely available at t. Prediction = y(t−L) + predicted change.

Benchmark: the naive forecast y(t) = y(t−L) ("nothing changed").
Validation: rolling-origin backtest that only trains on data published
before each origin (no look-ahead). The interval is the empirical 10–90 %
quantile range of backtest errors (split-conformal style, 80 % nominal).
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

from analytics.core.indicators import INDICATORS
from analytics.core.normalization import transform_indicator

RIDGE_ALPHA = 1.0

# Machine-learning challengers, benchmarked against the ridge on the same
# rolling backtest. The ridge stays in production unless a challenger beats it.
CHALLENGERS = {
    "gradient_boosting": lambda: HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=150, random_state=0),
    "random_forest": lambda: RandomForestRegressor(n_estimators=80, min_samples_leaf=5, max_features=0.7, random_state=0),
}
MIN_MONTHS = 24  # history needed to train and backtest the nowcast
MAX_LEAD = 2  # months; consistent with the lead-lag analysis


def _ridge_fit(X: np.ndarray, y: np.ndarray, alpha: float = RIDGE_ALPHA):
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    ym = y.mean()
    beta = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (y - ym))
    return {"mu": mu, "sd": sd, "beta": beta, "intercept": ym}


def _ridge_predict(m, X: np.ndarray) -> np.ndarray:
    return m["intercept"] + ((X - m["mu"]) / m["sd"]) @ m["beta"]


def build_design(panel: pd.DataFrame, target: str = "unemployment_rate") -> tuple[pd.DataFrame, list[str], int]:
    L = INDICATORS[target].publication_lag_months
    g = panel.groupby("territory_id")
    d = panel[["territory_id", "territory_name", "date"]].copy()
    d["y"] = panel[target]
    d["y_anchor"] = g[target].shift(L)
    d["y_momentum"] = d["y_anchor"] - g[target].shift(L + 3)
    feats = ["y_momentum"]
    for key, ind in INDICATORS.items():
        if ind.kind != "alternative" or key not in panel.columns or ind.publication_lag_months >= L:
            continue
        x = transform_indicator(panel, key)
        x = x.groupby(panel["territory_id"]).transform(lambda s: s.interpolate(limit=2, limit_area="inside"))
        xg = x.groupby(panel["territory_id"])
        # Official statistics react with a delay (see comparison.lead_lag), so the
        # signal is read over several windows ending at t-ℓ, ℓ ≥ its publication lag.
        for ell in range(ind.publication_lag_months, MAX_LEAD + 1):
            name = f"d_{key}" if ell == ind.publication_lag_months else f"d_{key}_l{ell}"
            d[name] = xg.shift(ell) - xg.shift(L + ell)
            feats.append(name)
    d["target_change"] = d["y"] - d["y_anchor"]
    return d, feats, L


def run_nowcast(panel: pd.DataFrame, target: str = "unemployment_rate", n_backtest: int = 24) -> dict:
    if target not in panel.columns:
        return {"available": False, "reason": f"{target} absent du dataset"}
    n_periods = panel["date"].nunique()
    if n_periods < MIN_MONTHS:
        return {"available": False,
                "reason": f"Séries trop courtes : {n_periods} période(s). Le nowcast apprend sur l'historique et demande "
                          f"au moins {MIN_MONTHS} mois de données mensuelles (chômage et signaux alternatifs)."}
    d, feats, L = build_design(panel, target)
    usable = d.dropna(subset=feats + ["y_anchor"])
    known = usable.dropna(subset=["y"])
    origins = sorted(known["date"].unique())[-n_backtest:]

    rows = []
    for t in origins:
        train = known[known["date"] <= t - pd.DateOffset(months=L)]
        test = known[known["date"] == t]
        if len(train) < 30 or test.empty:
            continue
        m = _ridge_fit(train[feats].to_numpy(), train["target_change"].to_numpy())
        pred = test["y_anchor"].to_numpy() + _ridge_predict(m, test[feats].to_numpy())
        frame = {"date": t, "territory_id": test["territory_id"].to_numpy(), "y": test["y"].to_numpy(),
                 "pred": pred, "naive": test["y_anchor"].to_numpy()}
        for name, factory in CHALLENGERS.items():  # same information set, same origins
            ml = factory().fit(train[feats].to_numpy(), train["target_change"].to_numpy())
            frame[name] = test["y_anchor"].to_numpy() + ml.predict(test[feats].to_numpy())
        rows.append(pd.DataFrame(frame))
    if not rows:
        return {"available": False, "reason": "Pas assez de mois où chômage officiel et signaux alternatifs sont tous deux mesurés."}
    bt = pd.concat(rows, ignore_index=True)
    err, err_naive = bt["pred"] - bt["y"], bt["naive"] - bt["y"]
    mae, mae_naive = float(err.abs().mean()), float(err_naive.abs().mean())
    q_lo, q_hi = np.quantile(err, [0.10, 0.90])
    coverage = float(((bt["y"] >= bt["pred"] - q_hi) & (bt["y"] <= bt["pred"] - q_lo)).mean())

    # Final model on everything published so far → nowcast unpublished months.
    m = _ridge_fit(known[feats].to_numpy(), known["target_change"].to_numpy())
    pending = usable[usable["y"].isna()]
    nowcasts = {}
    for tid, grp in pending.groupby("territory_id"):
        series = []
        for _, r in grp.sort_values("date").iterrows():
            x = r[feats].to_numpy(dtype=float)
            point = float(r["y_anchor"] + _ridge_predict(m, x[None, :])[0])
            contrib = (x - m["mu"]) / m["sd"] * m["beta"]
            z = dict(zip(feats, (x - m["mu"]) / m["sd"]))
            by_signal: dict[str, float] = {}
            for f, c in zip(feats, contrib):
                key = "momentum" if f == "y_momentum" else re.sub(r"_l\d+$", "", f.removeprefix("d_"))
                by_signal[key] = by_signal.get(key, 0.0) + float(c)
            moves = {k: ("hausse" if z.get("y_momentum" if k == "momentum" else f"d_{k}", 0) > 0 else "baisse") for k in by_signal}
            series.append({
                "date": r["date"].strftime("%Y-%m-%d"),
                "value": round(point, 2),
                "low": round(point - q_hi, 2),
                "high": round(point - q_lo, 2),
                "last_official": round(float(r["y_anchor"]), 2),
                "drivers": {f.removeprefix("d_"): round(float(c), 3) for f, c in zip(feats, contrib)},
                "baseline_drift": round(float(m["intercept"]), 3),
                "contributions": {k: round(v, 3) for k, v in sorted(by_signal.items(), key=lambda kv: -abs(kv[1]))},
                "moves": moves,
                "explanation": explain(point, float(r["y_anchor"]), by_signal, moves, target),
            })
        nowcasts[tid] = series

    history = {
        tid: [{"date": r.date.strftime("%Y-%m-%d"), "official": round(r.y, 2), "nowcast": round(r.pred, 2), "naive": round(r.naive, 2)}
              for r in g.itertuples()]
        for tid, g in bt.groupby("territory_id")
    }
    return {
        "available": True,
        "target": target,
        "target_label": INDICATORS[target].label,
        "publication_lag_months": L,
        "features": feats,
        "coefficients": {f: round(float(b / s), 4) for f, b, s in zip(feats, m["beta"], m["sd"])},
        "model_comparison": _compare_models(bt),
        "backtest": {
            "n_predictions": len(bt),
            "mae_model": round(mae, 3),
            "mae_naive": round(mae_naive, 3),
            "skill_vs_naive": round(1 - mae / mae_naive, 3) if mae_naive else None,
            "interval_nominal": 0.8,
            "interval_empirical_coverage": round(coverage, 3),
            "reading": (
                f"Le nowcast réduit l'erreur de {100 * (1 - mae / mae_naive):.0f} % par rapport à la méthode naïve "
                f"(MAE {mae:.2f} pt contre {mae_naive:.2f} pt)." if mae < mae_naive else
                f"Le nowcast ne bat pas la méthode naïve (MAE {mae:.2f} contre {mae_naive:.2f}) : à présenter honnêtement."
            ),
        },
        "nowcasts": nowcasts,
        "backtest_history": history,
    }


SIGNAL_NAMES = {  # (noun phrase, gender for "du/de la", plural)
    "job_offers": "offres d'emploi en ligne",
    "night_lights": "luminosité nocturne",
    "search_interest": "recherches web",
    "business_creations": "créations d'entreprises",
}


def _fr(x: float, nd: int = 1) -> str:
    return f"{x:.{nd}f}".replace(".", ",")


def _phrase(key: str, move: str, contrib: float) -> str:
    """'du recul des offres d'emploi en ligne (+0,36 pt)' when the signal's move is
    consistent with its effect; a neutral wording otherwise (several time windows of the
    same signal can pull in different directions)."""
    pts = f"{'+' if contrib >= 0 else '−'}{_fr(abs(contrib), 2)} pt"
    if key == "momentum":
        return f"de la tendance récente du chômage officiel ({pts})"
    name = SIGNAL_NAMES.get(key, key)
    art = "des" if name.split()[0].endswith("s") else "de la"
    consistent = (move == "baisse" and contrib > 0) or (move == "hausse" and contrib < 0)  # favourable signals
    if not consistent:
        return f"de l'évolution {art} {name} ({pts})"
    return f"{'du recul' if move == 'baisse' else 'de la hausse'} {art} {name} ({pts})"


def explain(point: float, anchor: float, by_signal: dict[str, float], moves: dict[str, str], target: str) -> str:
    """Plain-French explanation of one nowcast. For a linear model the contributions
    are exact and additive (they equal the SHAP values)."""
    delta = point - anchor
    verb = "monte" if delta > 0.02 else "baisse" if delta < -0.02 else "reste stable"
    label = INDICATORS[target].label.split(" (")[0].lower()
    head = (f"Le {label} estimé {verb} : {_fr(point)} % contre {_fr(anchor)} % au dernier chiffre publié "
            f"({'+' if delta >= 0 else '−'}{_fr(abs(delta), 2)} pt).")
    same_dir = [(k, v) for k, v in by_signal.items() if abs(v) >= 0.01 and (v > 0) == (delta > 0)]
    same_dir.sort(key=lambda kv: -abs(kv[1]))
    if not same_dir or verb == "reste stable":
        return head
    parts = [_phrase(k, moves.get(k, ""), v) for k, v in same_dir[:2]]
    first = parts[0]
    first = "du " + first[3:] if first.startswith("de le ") else first
    return head + " Surtout à cause " + first + (" et " + parts[1] if len(parts) > 1 else "") + "."


def _compare_models(bt: pd.DataFrame) -> dict:
    labels = {"naive": "Naïf (dernière valeur publiée)", "pred": "Ridge (retenu)",
              "gradient_boosting": "Gradient boosting", "random_forest": "Forêt aléatoire"}
    maes = {k: float((bt[k] - bt["y"]).abs().mean()) for k in labels if k in bt}
    best = min(maes, key=maes.get)
    return {
        "mae": {labels[k]: round(v, 3) for k, v in sorted(maes.items(), key=lambda kv: kv[1])},
        "best": labels[best],
        "reading": (
            f"Sur le même backtest, le meilleur modèle est « {labels[best]} » (MAE {maes[best]:.2f} pt). "
            + ("Le modèle linéaire simple bat les modèles de machine learning : avec 8 provinces et ~80 mois, "
               "la sobriété gagne et reste explicable." if best == "pred" else
               "Un modèle de machine learning bat le ridge : à adopter s'il reste stable sur les données réelles.")
        ),
    }


def apply_nowcast_to_scores(model, nowcast: dict, target: str = "unemployment_rate") -> None:
    """Replace stale (carried-forward) official values by their nowcast in the TPI,
    so the latest index reflects fresh signals instead of 3-month-old data."""
    if not nowcast.get("available") or f"s_{target}" not in model.scores:
        return
    s = model.scores
    s["employment_source"] = np.where(s.get(f"stale_{target}", False), "stale", "official")
    for tid, series in nowcast["nowcasts"].items():
        for p in series:
            mask = (s["territory_id"] == tid) & (s["date"] == pd.Timestamp(p["date"]))
            s.loc[mask, f"t_{target}"] = p["value"]
            s.loc[mask, f"s_{target}"] = model.rescore(target, p["value"])
            s.loc[mask, "employment_source"] = "nowcast"
    comp = INDICATORS[target].component
    cols = [f"s_{k}" for k in model.indicators if INDICATORS[k].component == comp]
    s[comp] = s[cols].mean(axis=1, skipna=True)
    s["pulse_score"], s["coverage"] = model.pulse(s, model.weights)
