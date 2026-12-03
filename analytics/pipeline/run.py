"""End-to-end analytics run: panel → JSON files consumed by the API/frontend (Person 3).

    python -m analytics.pipeline.run                       # synthetic data
    python -m analytics.pipeline.run --input data/processed/territorial_data.csv
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from analytics.analysis import alerts as alerts_mod
from analytics.analysis.comparison import lead_lag, ranking, trend
from analytics.core.indicators import (
    COMPONENTS,
    EXPERT_WEIGHTS,
    INDICATORS,
    registry_as_dict,
)
from analytics.core.loader import load_panel, prepare_panel, source_info
from analytics.core.scoring import MIN_COVERAGE, PulseModel
from analytics.core.textfmt import frnum
from analytics.decision.budget_optimizer import (
    efficiency_equity_frontier,
    optimise_budget,
)
from analytics.decision.crash_test import EXPOSURE, exposure_from_p1, stress_test
from analytics.decision.investment_priority import investment_priority
from analytics.decision.policy_evaluation import evaluate_policy
from analytics.decision.recommendations import recommend
from analytics.decision.simulator import goal_seek
from analytics.mock.generator import POLICY, generate_mock_panel
from analytics.models.nowcasting import apply_nowcast_to_scores, run_nowcast
from analytics.models.typology import typology
from analytics.models.weighting import weight_sensitivity
from analytics.pipeline.ai_overview import build_ai_pipeline

ROOT = Path(__file__).resolve().parents[2]
REAL_DATA = ROOT / "data" / "processed" / "territorial_data.csv"  # P1's deliverable
# Assumption to be validated by the team: territories with identified tourism assets.
NEGATIVE = ("decrochage", "declin_structurel", "multi_degradation")
TOURISM_POTENTIAL = {"Tanger-Assilah", "Tétouan", "M'diq-Fnideq", "Larache", "Al Hoceïma", "Chefchaouen"}


def _r(x, nd=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), nd)


def narrative(name: str, row: pd.Series, tr: dict, rank: int, n: int, group: str, alerts: list, comp_change: dict, weights: dict) -> str:
    """Template-based French summary, readable by a non-specialist (no LLM needed)."""
    parts = [f"{name} affiche un Territorial Pulse de {row['pulse_score']:.0f}/100 ({rank}e sur {n}, profil « {group} »)."]
    if tr["variation"] is not None:
        verb = {"improving": "progresse", "declining": "recule", "stable": "reste stable"}[tr["direction"]]
        parts.append(f"L'indice {verb} ({tr['variation']:+.1f} pts sur 3 mois).")
    # Driver = component whose weighted change contributes most in the direction of the TPI move.
    sign = 0 if tr["direction"] == "stable" else np.sign(tr["variation"] or 0)
    contrib = {c: weights[c] * v for c, v in comp_change.items() if v is not None and np.sign(v) == sign and abs(v) >= 2}
    if sign != 0 and contrib:
        top = max(contrib, key=lambda c: abs(contrib[c]))
        parts.append(f"Principal moteur de cette évolution : « {COMPONENTS[top]['label']} » ({comp_change[top]:+.1f} pts).")
    strong = max(COMPONENTS, key=lambda c: row[c] if pd.notna(row[c]) else -1)
    weak = min(COMPONENTS, key=lambda c: row[c] if pd.notna(row[c]) else 101)
    if pd.notna(row[strong]) and pd.notna(row[weak]) and row[strong] - row[weak] < 5:
        parts.append(f"Profil équilibré : {COMPONENTS[strong]['label'].lower()} et {COMPONENTS[weak]['label'].lower()} au même niveau.")
    else:
        parts.append(f"Point fort : {COMPONENTS[strong]['label'].lower()} ; point de vigilance : {COMPONENTS[weak]['label'].lower()}.")
    if alerts:
        parts.append(f"{len(alerts)} alerte(s) active(s).")
    return frnum(" ".join(parts))


def _quality_summary(quality: dict | None) -> dict | None:
    """Keep from P1's quality report what the analytics and the frontend must show."""
    if not quality:
        return None
    cov = quality.get("coverage", {})
    return {
        "completeness_rate": cov.get("completeness_rate"),
        "by_indicator": cov.get("by_indicator"),
        "missing": [{k: m.get(k) for k in ("territory_name", "indicator", "reason")} for m in quality.get("missing", [])],
        "display_guidance": quality.get("display_guidance"),
        "checks_passed": sum(c.get("status") == "pass" for c in quality.get("checks", [])),
        "checks_total": len(quality.get("checks", [])),
        "warnings": quality.get("warnings", []),
        "dataset_version": quality.get("dataset_version"),
    }


def run(panel: pd.DataFrame, warnings: list[str] | None = None, policy: dict | None = None,
        exposure: dict | None = None, calibration: dict | None = None, quality: dict | None = None) -> dict:
    warnings = list(warnings or [])
    n_periods = panel["date"].nunique()
    time_series = n_periods >= 13  # trends, alerts and lead-lag need at least a year of monthly history
    model = PulseModel(EXPERT_WEIGHTS).fit(panel)
    nowcast = run_nowcast(panel)
    apply_nowcast_to_scores(model, nowcast)

    rank_df = ranking(model)
    stress = stress_test(model, exposure=exposure or EXPOSURE, calibration=calibration)
    n = len(rank_df)
    sens = weight_sensitivity(model)
    typo = typology(model)
    current = alerts_mod.current_alerts(model)
    prio = {p["territory_id"]: p for p in investment_priority(model, panel)}
    last = model.latest_date
    s = model.scores
    prev3 = s[s["date"] == last - pd.DateOffset(months=3)].set_index("territory_id")
    prev12 = s[s["date"] == last - pd.DateOffset(months=12)].set_index("territory_id")

    territories = []
    for _, row in rank_df.iterrows():
        tid = row["territory_id"]
        tr = trend(model, tid)
        t_alerts = [a for a in current if a["territory_id"] == tid]
        comp_change = {c: _r(row[c] - prev3.loc[tid, c]) if tid in prev3.index else None for c in COMPONENTS}
        ctx = {c: _r(row[c]) for c in COMPONENTS}
        ctx.update({
            "pulse_score": float(row["pulse_score"]),
            "tpi_change_3m": tr["variation"],
            "tpi_change_12m": tr["variation_12m"],
            "business_change_12m": _r(row["business"] - prev12.loc[tid, "business"]) if tid in prev12.index else None,
            "tourism_potential": row["territory_name"] in TOURISM_POTENTIAL,
            "n_alerts_negative": sum(a["type"] in NEGATIVE for a in t_alerts),
            "alert_messages": [a["message"] for a in t_alerts if a["type"] in NEGATIVE],
            "stress_worst_loss": stress["territories"][tid]["worst_loss"],
            "stress_worst_label": stress["territories"][tid]["worst_scenario_label"],
            "stress_main_exposure": stress["territories"][tid]["main_exposure_label"],
        })
        stale = [k for k in model.indicators if bool(row.get(f"stale_{k}", False))]
        target = min(100.0, float(row["pulse_score"]) + 5)
        levers = [goal_seek(model, tid, k, target) for k in model.indicators]
        reachable = [lv for lv in levers if lv["reachable"]]
        best_lever = min(reachable, key=lambda lv: abs(lv["required_change_pct"])) if reachable else levers[0]
        territories.append({
            "territory_id": tid,
            "territory_name": row["territory_name"],
            "region": row["region"],
            "period": last.strftime("%Y-%m"),
            "pulse_score": _r(row["pulse_score"]),
            "coverage": _r(row["coverage"], 2),
            "reliable": bool(row["coverage"] >= MIN_COVERAGE),
            "rank": int(row["rank"]),
            "rank_interval": [sens["per_territory"][tid]["rank_p05"], sens["per_territory"][tid]["rank_p95"]],
            "gap_to_regional_mean": _r(row["gap_to_regional_mean"]),
            "scores": {c: _r(row[c]) for c in COMPONENTS},
            "indicator_scores": {k: _r(row[f"s_{k}"]) for k in model.indicators},
            "stale_indicators": stale,
            "employment_source": row.get("employment_source", "official"),
            "trend": tr,
            "component_change_3m": comp_change,
            "typology": typo["assignment"].get(tid),
            "typology_explanation": typo.get("explanations", {}).get(tid),
            "geopolitical_exposure": {k: v for k, v in stress["territories"][tid].items() if k != "territory_name"},
            "alerts": t_alerts,
            "investment_priority": prio[tid],
            "nowcast": nowcast.get("nowcasts", {}).get(tid, []),
            "lever_to_gain_5pts": best_lever,
            "recommendations": recommend(ctx),
            "narrative": narrative(row["territory_name"], row, tr, int(row["rank"]), n, typo["assignment"].get(tid, "-"), t_alerts, comp_change, model.weights),
        })

    timeseries = {
        tid: [{"date": d.strftime("%Y-%m-%d"), "pulse_score": _r(p), **{c: _r(r[c]) for c in COMPONENTS}}
              for d, p, (_, r) in zip(g["date"], g["pulse_score"], g.iterrows())]
        for tid, g in s.sort_values("date").groupby("territory_id")
    }
    regional = s.groupby("date")["pulse_score"].mean()

    policy_eval = None
    if policy and policy.get("territory_id") in set(s["territory_id"]):
        policy_eval = evaluate_policy(model, [policy["territory_id"]], policy["start"])

    measured_weight = float(rank_df["coverage"].median())
    missing_ind = [k for k in INDICATORS if k not in model.indicators and k not in model.excluded]
    lead = lead_lag(panel) if time_series else []
    capabilities = {
        "ranking": True, "territory_sheet": True, "recommendations": True, "typology": True,
        "weights_robustness": True, "simulator": True, "crash_test": True, "budget_optimizer": True,
        "time_series": time_series, "trends": time_series, "alerts": time_series,
        "nowcast": bool(nowcast.get("available")), "lead_lag": bool(lead), "policy_evaluation": policy_eval is not None,
    }
    result = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "latest_period": last.strftime("%Y-%m") if time_series else last.strftime("%Y"),
            "data_mode": "séries mensuelles" if time_series else f"photographie annuelle ({n_periods} période)",
            "n_periods": int(n_periods),
            "is_synthetic": bool(panel["is_synthetic"].any()),
            "warning": "DONNÉES FICTIVES — ne pas présenter comme des statistiques réelles." if panel["is_synthetic"].any() else None,
            "index_notice": None if measured_weight >= 0.99 else frnum(
                f"TPI partiel : {measured_weight:.0%} du poids de l'indice repose sur des données mesurées "
                f"({', '.join(COMPONENTS[c]['label'].lower() for c in COMPONENTS if rank_df[c].notna().any())}). "
                f"Composantes sans donnée : {', '.join(COMPONENTS[c]['label'].lower() for c in COMPONENTS if not rank_df[c].notna().any())}."),
            "capabilities": capabilities,
            "sources_by_indicator": source_info(panel),
            "excluded_indicators": model.excluded,
            "missing_indicators": missing_ind,
            "nowcast_unavailable_reason": None if nowcast.get("available") else nowcast.get("reason"),
            "data_quality": _quality_summary(quality),
            "data_warnings": warnings,
        },
        "methodology": {
            "formula": "TPI = " + " + ".join(f"{w:.2f}·{COMPONENTS[c]['letter']}" for c, w in model.weights.items()),
            "weights": model.weights,
            "normalisation": "Transformations (par habitant, log, désaisonnalisation) puis min-max sur bornes robustes P2–P98 calculées sur tout le panel (comparables dans le temps et entre territoires).",
            "missing_values": f"Dernière valeur connue reportée au plus 3 mois (signalée 'stale') ; chômage remplacé par son nowcast ; TPI calculé sur les composantes disponibles, couverture minimale {MIN_COVERAGE:.0%}.",
            "indicators": registry_as_dict(),
        },
        "region_summary": {
            "regional_tpi": _r(rank_df["pulse_score"].mean()),
            "regional_tpi_change_12m": _r(regional.iloc[-1] - regional.get(last - pd.DateOffset(months=12), np.nan)),
            "top": rank_df.iloc[0]["territory_name"],
            "bottom": rank_df.iloc[-1]["territory_name"],
            "spread_top_bottom": _r(rank_df["pulse_score"].iloc[0] - rank_df["pulse_score"].iloc[-1]),
            "n_alerts": len(current),
        },
        "territories": territories,
        "ranking": [{"rank": t["rank"], "territory_id": t["territory_id"], "territory_name": t["territory_name"], "pulse_score": t["pulse_score"], "rank_interval": t["rank_interval"]} for t in territories],
        "typology": typo,
        "alerts": current,
        "validation": {
            "weight_sensitivity": sens,
            "lead_lag": lead,
            "nowcast_backtest": {k: nowcast[k] for k in ("target", "publication_lag_months", "backtest", "coefficients", "model_comparison") if k in nowcast},
            "alerts_backtest": alerts_mod.backtest_alerts(model) if time_series else {
                "available": False, "reason": "Rejeu impossible : une seule période, pas d'historique."},
        },
        "policy_evaluation": policy_eval,
        "stress_test": stress,
        "budget_optimisation": {
            **optimise_budget(model, panel, 500, 1.0, tourism_potential=TOURISM_POTENTIAL),
            "frontier": efficiency_equity_frontier(model, panel, 500, tourism_potential=TOURISM_POTENTIAL),
        },
        "timeseries": timeseries,
        "regional_timeseries": {d.strftime("%Y-%m-%d"): _r(v) for d, v in regional.items()},
        "nowcast_history": nowcast.get("backtest_history", {}),
    }
    result["ai_pipeline"] = build_ai_pipeline(result)
    return result


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%d")
    raise TypeError(type(o))


def write_outputs(result: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "analytics.json": result,
        "ranking.json": result["ranking"],
        "territories.json": result["territories"],
        "timeseries.json": {"territories": result["timeseries"], "regional": result["regional_timeseries"]},
        "validation.json": result["validation"],
        "ai_pipeline.json": result["ai_pipeline"],
    }
    paths = []
    for name, payload in files.items():
        p = out_dir / name
        p.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default), encoding="utf-8")
        paths.append(p)
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description="Territorial Pulse — moteur d'analyse")
    ap.add_argument("--input", help="CSV/JSON/Parquet de P1 (par défaut : data/processed/territorial_data.csv s'il existe)")
    ap.add_argument("--mock", action="store_true", help="utiliser les données fictives (démonstration complète, séries mensuelles)")
    ap.add_argument("--exposure", help="exposure_data.csv de P1 (par défaut : à côté de --input s'il existe)")
    ap.add_argument("--quality", help="data_quality_report.json de P1 (par défaut : à côté de --input s'il existe)")
    ap.add_argument("--out", help="dossier de sortie (par défaut : outputs/, ou outputs/fictif/ avec --mock)")
    args = ap.parse_args()
    exposure = calibration = quality = None
    if not args.mock and not args.input and REAL_DATA.exists():
        args.input = str(REAL_DATA)
    args.out = args.out or str(ROOT / "outputs" / ("fictif" if args.mock or not args.input else ""))
    if args.input:
        panel, warnings = load_panel(args.input)
        policy = None
        here = Path(args.input).parent
        exp_path = Path(args.exposure) if args.exposure else here / "exposure_data.csv"
        q_path = Path(args.quality) if args.quality else here / "data_quality_report.json"
        if exp_path.exists():
            exposure, calibration = exposure_from_p1(exp_path)
        if q_path.exists():
            quality = json.loads(q_path.read_text(encoding="utf-8"))
    else:
        panel, warnings = prepare_panel(generate_mock_panel())
        policy = POLICY
    result = run(panel, warnings, policy, exposure, calibration, quality)
    for p in write_outputs(result, Path(args.out)):
        print(f"écrit : {p}")
    m, rs, v = result["meta"], result["region_summary"], result["validation"]
    print(f"\nPériode {m['latest_period']} ({m['data_mode']}) — TPI régional {rs['regional_tpi']} — {rs['n_alerts']} alerte(s)")
    for t in result["ranking"]:
        print(f"  {t['rank']}. {t['territory_name']:<16} {t['pulse_score']:>5}  rang possible {t['rank_interval']}")
    print()
    if m["index_notice"]:
        print("ℹ " + m["index_notice"])
    for k, why in m["excluded_indicators"].items():
        print(f"ℹ {k} : {why}")
    print("ℹ " + (v["nowcast_backtest"].get("backtest", {}).get("reading") or f"Nowcast : {m['nowcast_unavailable_reason']}"))
    print("ℹ " + v["weight_sensitivity"]["summary"])
    off = [k for k, ok in m["capabilities"].items() if not ok]
    if off:
        print("ℹ Indisponible avec ces données : " + ", ".join(off))
    if result["policy_evaluation"]:
        print(result["policy_evaluation"]["reading"])
    if m["warning"]:
        print("\n⚠ " + m["warning"])


if __name__ == "__main__":
    main()
