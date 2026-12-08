"""Budget optimiser (prescriptive decision support).

Question: « J'ai B millions de dirhams. Comment les répartir entre provinces et
leviers pour améliorer le plus le TPI, avec plus ou moins de priorité à l'équité ? »

Model
-----
* Each lever (formation, entrepreneuriat, tourisme, zones d'activité, numérique)
  moves some indicators. Effect for x MDH in a province of population P:
      relative change = max_effect × (1 − exp(−(x / (P/100 000)) / saturation))
  i.e. money per inhabitant matters and returns are decreasing.
* The changed indicators are re-scored with the exact TPI arithmetic.
* Objective = Σ_p  pop_share_p × (1 + equity × need_p) × ΔTPI_p ,  need_p = (100 − TPI_p)/100.
  equity = 0 → maximise the population-weighted gain; equity ↑ → favour lagging provinces.
* Greedy marginal allocation in chunks: optimal for separable concave gains
  (each chunk goes where it buys the most weighted TPI).

Benchmarks: « saupoudrage » (equal split) and « prorata population ». The
optimiser must beat both, otherwise it is not worth presenting.
Lever effects are HYPOTHESES to calibrate with programme evaluations; the
optimiser shows the logic of the decision, not a budget to adopt as is.
"""
from __future__ import annotations

import math

import pandas as pd

from analytics.core.indicators import INDICATORS
from analytics.core.scoring import PulseModel

LEVERS: dict[str, dict] = {
    "training": {
        "label": "Formation et insertion",
        "effects": {"unemployment_rate": -0.15, "job_offers": 0.15},
        "saturation": 12.0,  # MDH per 100,000 inhabitants giving ~63 % of the max effect
    },
    "entrepreneurship": {
        "label": "Appui à l'entrepreneuriat",
        "effects": {"business_creations": 0.20, "establishment_count": 0.10, "job_offers": 0.08, "unemployment_rate": -0.03},
        "saturation": 25.0,
    },
    "tourism": {
        "label": "Tourisme (offre, accès, promotion)",
        "effects": {"tourist_nights": 0.40, "search_interest": 0.08},
        "saturation": 15.0,
        "requires": "tourism_potential",
    },
    "infrastructure": {
        "label": "Zones d'activité et infrastructures",
        "effects": {"night_lights": 0.25, "job_offers": 0.30, "business_creations": 0.10, "establishment_count": 0.05, "unemployment_rate": -0.06},
        "saturation": 30.0,
    },
    "digital": {
        "label": "Connectivité numérique",
        "effects": {"search_interest": 0.10, "business_creations": 0.05, "establishment_count": 0.02, "job_offers": 0.05},
        "saturation": 20.0,
    },
}
NO_POTENTIAL_FACTOR = 0.3  # a tourism lever in a province without identified assets works 3x less


class FastScorer:
    """Numpy re-implementation of decision.simulator.what_if for the latest period (thousands of calls)."""

    def __init__(self, model: PulseModel):
        latest = model.latest().set_index("territory_id")
        self.ids = list(latest.index)
        self.names = latest["territory_name"].to_dict()
        self.weights = model.weights
        self.ind = {k: INDICATORS[k] for k in model.indicators}
        self.bounds = {k: (model.bounds[k].low, model.bounds[k].high) for k in model.indicators}
        self.t = {tid: {k: latest.loc[tid, f"t_{k}"] for k in model.indicators} for tid in self.ids}

    def tpi(self, tid: str, changes: dict[str, float]) -> float:
        comp: dict[str, list[float]] = {}
        for k, ind in self.ind.items():
            t = self.t[tid][k]
            if t is None or (isinstance(t, float) and math.isnan(t)):
                continue
            p = max(changes.get(k, 0.0), -0.9)
            tn = t + math.log1p(p) if ind.log else t * (1 + p)
            lo, hi = self.bounds[k]
            s = min(max((tn - lo) / (hi - lo), 0.0), 1.0) * 100
            comp.setdefault(ind.component, []).append(100 - s if ind.direction < 0 else s)
        num = den = 0.0
        for c, w in self.weights.items():
            if c in comp:
                num += w * sum(comp[c]) / len(comp[c])
                den += w
        return num / den


def lever_changes(alloc: dict[str, float], population: float, tourism_potential: bool, levers=LEVERS) -> dict[str, float]:
    per100k = max(population, 1.0) / 100_000
    out: dict[str, float] = {}
    for lv, x in alloc.items():
        if x <= 0:
            continue
        spec = levers[lv]
        reach = 1 - math.exp(-(x / per100k) / spec["saturation"])
        factor = NO_POTENTIAL_FACTOR if spec.get("requires") == "tourism_potential" and not tourism_potential else 1.0
        for k, e in spec["effects"].items():
            out[k] = out.get(k, 0.0) + e * reach * factor
    return out


def _evaluate(scorer, alloc, pop, potential, base, weight):
    after = {tid: scorer.tpi(tid, lever_changes(alloc[tid], pop[tid], potential[tid])) for tid in scorer.ids}
    gain = {tid: after[tid] - base[tid] for tid in scorer.ids}
    objective = sum(weight[t] * gain[t] for t in scorer.ids)
    pop_tot = sum(pop.values())
    mean_gain = sum(pop[t] * gain[t] for t in scorer.ids) / pop_tot
    spread_before = max(base.values()) - min(base.values())
    spread_after = max(after.values()) - min(after.values())
    return {"after": after, "gain": gain, "objective": objective, "mean_gain": mean_gain,
            "spread_change": spread_after - spread_before}


def optimise_budget(model: PulseModel, panel: pd.DataFrame, budget: float = 500.0, equity: float = 1.0,
                    step: float = 5.0, tourism_potential: set[str] | None = None, levers=LEVERS) -> dict:
    scorer = FastScorer(model)
    last = panel["date"].max()
    pop = (panel[panel["date"] == last].set_index("territory_id")["population"].reindex(scorer.ids).fillna(100_000).to_dict()
           if "population" in panel.columns else {t: 100_000.0 for t in scorer.ids})
    potential = {t: (scorer.names[t] in tourism_potential) if tourism_potential is not None else True for t in scorer.ids}
    base = {t: scorer.tpi(t, {}) for t in scorer.ids}
    pop_tot = sum(pop.values())
    weight = {t: pop[t] / pop_tot * (1 + equity * (100 - base[t]) / 100) for t in scorer.ids}

    alloc = {t: {lv: 0.0 for lv in levers} for t in scorer.ids}
    current = dict(base)
    for _ in range(int(round(budget / step))):
        best, best_gain = None, -1.0
        for t in scorer.ids:
            for lv in levers:
                trial = dict(alloc[t])
                trial[lv] += step
                g = weight[t] * (scorer.tpi(t, lever_changes(trial, pop[t], potential[t], levers)) - current[t])
                if g > best_gain:
                    best, best_gain = (t, lv), g
        if best is None or best_gain <= 1e-9:
            break
        t, lv = best
        alloc[t][lv] += step
        current[t] = scorer.tpi(t, lever_changes(alloc[t], pop[t], potential[t], levers))

    optimal = _evaluate(scorer, alloc, pop, potential, base, weight)
    n = len(scorer.ids)
    equal = {t: {lv: budget / n / len(levers) for lv in levers} for t in scorer.ids}
    prorata = {t: {lv: budget * pop[t] / pop_tot / len(levers) for lv in levers} for t in scorer.ids}
    bench = {name: _evaluate(scorer, a, pop, potential, base, weight) for name, a in
             [("saupoudrage", equal), ("prorata_population", prorata)]}

    territories = []
    for t in sorted(scorer.ids, key=lambda t: -sum(alloc[t].values())):
        territories.append({
            "territory_id": t,
            "territory_name": scorer.names[t],
            "budget": round(sum(alloc[t].values()), 1),
            "by_lever": {lv: round(v, 1) for lv, v in alloc[t].items() if v > 0},
            "tpi_before": round(base[t], 1),
            "tpi_after": round(optimal["after"][t], 1),
            "gain": round(optimal["gain"][t], 2),
        })
    best_bench = max(bench.values(), key=lambda b: b["objective"])
    uplift = (optimal["objective"] / best_bench["objective"] - 1) * 100 if best_bench["objective"] > 0 else None
    return {
        "budget_mdh": budget,
        "equity": equity,
        "step_mdh": step,
        "levers": {k: {"label": v["label"], "effects": v["effects"], "saturation": v["saturation"],
                       "requires": v.get("requires")} for k, v in levers.items()},
        "territories": territories,
        "by_lever_total": {lv: round(sum(alloc[t][lv] for t in scorer.ids), 1) for lv in levers},
        "metrics": {
            "optimised": {"objective": round(optimal["objective"], 3), "mean_gain": round(optimal["mean_gain"], 2),
                          "spread_change": round(optimal["spread_change"], 2)},
            **{k: {"objective": round(b["objective"], 3), "mean_gain": round(b["mean_gain"], 2),
                   "spread_change": round(b["spread_change"], 2)} for k, b in bench.items()},
        },
        "uplift_vs_best_naive_pct": None if uplift is None else round(uplift, 1),
        "reading": (
            f"Avec {budget:.0f} MDH, l'allocation optimisée produit {uplift:+.0f} % d'amélioration pondérée "
            f"de plus que la meilleure répartition naïve." if uplift is not None else ""
        ),
        "caveat": "Effets des leviers = hypothèses à calibrer (évaluations de programmes). Outil d'aide à l'arbitrage, pas un budget à adopter tel quel.",
        "population": {t: float(pop[t]) for t in scorer.ids},
        "tourism_potential": {t: bool(potential[t]) for t in scorer.ids},
    }


def efficiency_equity_frontier(model: PulseModel, panel: pd.DataFrame, budget: float = 500.0,
                               equities=(0, 0.5, 1, 2, 3, 5), **kw) -> dict:
    """The price of equity: for each equity setting, the average gain vs the change in the
    gap between the best and the worst province. The choice between points is political;
    the tool makes its cost visible."""
    pts = []
    for e in equities:
        r = optimise_budget(model, panel, budget, e, **kw)
        pts.append({"equity": e, "mean_gain": r["metrics"]["optimised"]["mean_gain"],
                    "spread_change": r["metrics"]["optimised"]["spread_change"]})
    a, b = pts[0], pts[-1]
    return {
        "budget_mdh": budget,
        "points": pts,
        "reading": (
            f"Passer d'une allocation purement efficace à une allocation très équitable coûte "
            f"{a['mean_gain'] - b['mean_gain']:.2f} pt de gain moyen, mais réduit l'écart entre provinces de "
            f"{a['spread_change'] - b['spread_change']:.1f} pts supplémentaires."
        ),
    }
