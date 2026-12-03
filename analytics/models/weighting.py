"""Learned and alternative weights for the TPI, and robustness of the ranking to the weights.

* equal weights, PCA weights (unsupervised: loadings of the first principal component),
  entropy weights (unsupervised: components that discriminate more weigh more);
* Monte Carlo sensitivity: 2,000 Dirichlet weight draws around the current weights.
"""
from __future__ import annotations

import numpy as np

from analytics.core.indicators import COMPONENTS, EXPERT_WEIGHTS
from analytics.core.scoring import PulseModel, _normalise_weights


def _measured(model: PulseModel):
    """Component scores restricted to the components that are actually measured."""
    cols = [c for c in COMPONENTS if model.scores[c].notna().any()]
    return model.scores[cols].dropna()


def equal_weights(model: PulseModel) -> dict[str, float]:
    return _normalise_weights({c: 1.0 for c in COMPONENTS})


def pca_weights(model: PulseModel) -> dict[str, float]:
    """Weights ∝ |loadings| of the first principal component of the component
    scores: components that move together with the common factor weigh more."""
    m = _measured(model)
    z = (m - m.mean()) / m.std(ddof=0).replace(0, 1)
    _, _, vt = np.linalg.svd(z.to_numpy(), full_matrices=False)
    return _normalise_weights({c: 0.0 for c in COMPONENTS} | dict(zip(m.columns, np.abs(vt[0]))))


def entropy_weights(model: PulseModel) -> dict[str, float]:
    """Entropy weight method: components that discriminate more between
    territories (higher dispersion) receive more weight."""
    m = _measured(model) + 1e-9
    p = m / m.sum()
    e = -(p * np.log(p)).sum() / np.log(len(m))
    return _normalise_weights({c: 0.0 for c in COMPONENTS} | (1 - e).to_dict())


WEIGHT_METHODS = {
    "expert": lambda model: dict(EXPERT_WEIGHTS),
    "equal": equal_weights,
    "pca": pca_weights,
    "entropy": entropy_weights,
}


def weight_sensitivity(model: PulseModel, n_draws: int = 2000, concentration: float = 40.0, seed: int = 0) -> dict:
    """How robust is the latest ranking to the choice of weights?

    1. Monte Carlo: draw weight vectors from a Dirichlet centred on the current
       weights and record each territory's rank → rank interval and P(top 3).
    2. Alternative methods (equal, PCA, entropy): Spearman correlation of the
       resulting ranking with the expert ranking.
    """
    rng = np.random.default_rng(seed)
    latest = model.latest().reset_index(drop=True)
    comps = list(model.weights)
    base_w = np.array([model.weights[c] for c in comps])
    vals = latest[comps].to_numpy(dtype=float)
    present = ~np.isnan(vals)
    draws = rng.dirichlet(base_w * concentration, size=n_draws)  # (n_draws, n_comp)
    num = np.einsum("tc,dc->dt", np.nan_to_num(vals), draws)
    den = np.einsum("tc,dc->dt", present.astype(float), draws)
    tpi = num / np.where(den > 0, den, np.nan)
    ranks = (-tpi).argsort(axis=1).argsort(axis=1) + 1  # 1 = best
    n = len(latest)
    per_territory = {}
    for i, tid in enumerate(latest["territory_id"]):
        r = ranks[:, i]
        per_territory[tid] = {
            "rank_median": int(np.median(r)),
            "rank_p05": int(np.percentile(r, 5)),
            "rank_p95": int(np.percentile(r, 95)),
            "prob_top3": round(float((r <= 3).mean()), 3),
            "prob_bottom3": round(float((r > n - 3).mean()), 3),
        }
    base_rank = latest["pulse_score"].rank(ascending=False)
    methods = {}
    for name, fn in WEIGHT_METHODS.items():
        w = _normalise_weights(fn(model))
        alt, _ = PulseModel.pulse(latest, w)
        rho = base_rank.corr(alt.rank(ascending=False), method="pearson")  # Pearson on ranks = Spearman
        methods[name] = {"weights": {k: round(v, 3) for k, v in w.items()}, "spearman_vs_current": round(float(rho), 3)}
    stable = sum(v["rank_p95"] - v["rank_p05"] <= 1 for v in per_territory.values())
    return {
        "n_draws": n_draws,
        "per_territory": per_territory,
        "methods": methods,
        "summary": f"{stable}/{n} territoires gardent un rang stable (±1) quels que soient les poids tirés.",
    }
