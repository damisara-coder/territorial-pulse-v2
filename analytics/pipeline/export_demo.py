"""Build the self-contained demo page (demo/index.html) from the analytics results.

    python -m analytics.pipeline.export_demo                 # synthetic data
    python -m analytics.pipeline.export_demo --input data/processed/territorial_data.csv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from analytics.core.indicators import COMPONENTS, INDICATORS
from analytics.core.loader import load_panel, prepare_panel
from analytics.core.scoring import PulseModel
from analytics.decision.crash_test import exposure_from_p1
from analytics.mock.generator import POLICY, generate_mock_panel
from analytics.models.nowcasting import apply_nowcast_to_scores, run_nowcast
from analytics.pipeline.run import REAL_DATA, ROOT, _json_default, run


def _arr(series, nd=1):
    return [None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), nd) for v in series]


def build(panel, warnings, policy, exposure=None, calibration=None, quality=None) -> dict:
    res = run(panel, warnings, policy, exposure, calibration, quality)
    # Same model state as the pipeline (nowcast applied) for the simulator parameters.
    model = PulseModel().fit(panel)
    apply_nowcast_to_scores(model, run_nowcast(panel))
    latest = model.latest().set_index("territory_id")

    dates = sorted(panel["date"].unique())
    raw = {}
    for tid, g in panel.groupby("territory_id"):
        g = g.set_index("date").reindex(dates)
        raw[tid] = {
            "lights": _arr(g["night_lights"].ffill(), 2) if "night_lights" in g else [],
            "unemployment": _arr(g["unemployment_rate"], 2) if "unemployment_rate" in g else [],
        }
    last = panel["date"].max()
    facts = {}
    for _, r in panel[panel["date"] == last].iterrows():
        f = {k: (None if pd.isna(r.get(k)) else float(r.get(k))) for k in
             ("unemployment_rate", "establishment_count", "population", "tourist_nights") if k in panel.columns}
        if f.get("establishment_count") is not None and f.get("population"):
            f["establishments_per_10k"] = round(f["establishment_count"] / f["population"] * 10_000, 1)
        facts[r["territory_id"]] = f
    series = {}
    for tid, pts in res["timeseries"].items():
        series[tid] = {k: [p[k] for p in pts] for k in ["pulse_score", *COMPONENTS]}

    sim = {
        "weights": model.weights,
        "indicators": {
            k: {"label": INDICATORS[k].label, "component": INDICATORS[k].component, "direction": INDICATORS[k].direction,
                "log": INDICATORS[k].log, "low": model.bounds[k].low, "high": model.bounds[k].high}
            for k in model.indicators
        },
        "t": {tid: {k: (None if np.isnan(latest.loc[tid, f"t_{k}"]) else float(latest.loc[tid, f"t_{k}"])) for k in model.indicators}
              for tid in latest.index},
    }
    return {
        "meta": res["meta"],
        "methodology": {k: res["methodology"][k] for k in ("formula", "weights")},
        "components": {c: v["label"] for c, v in COMPONENTS.items()},
        "dates": [d.strftime("%Y-%m") for d in dates],
        "regional": list(res["regional_timeseries"].values()),
        "series": series,
        "raw": raw,
        "territories": res["territories"],
        "region_summary": res["region_summary"],
        "typology": res["typology"],
        "alerts": res["alerts"],
        "validation": {
            "lead_lag": res["validation"]["lead_lag"],
            "nowcast": res["validation"]["nowcast_backtest"],
            "alerts_backtest": res["validation"]["alerts_backtest"],
            "weights": {k: v for k, v in res["validation"]["weight_sensitivity"].items() if k != "per_territory"},
        },
        "nowcast_history": res["nowcast_history"],
        "policy": res["policy_evaluation"],
        "stress": {k: res["stress_test"][k] for k in ("channels", "exposure", "elasticities", "headline", "method", "calibration", "measured_finding")}
        | {"scenarios": {k: {kk: v[kk] for kk in ("label", "story", "shocks", "positive")} for k, v in res["stress_test"]["scenarios"].items()}},
        "sim": sim,
        "facts": facts,
        "optim": {k: res["budget_optimisation"][k] for k in ("levers", "population", "tourism_potential", "frontier", "caveat")},
        "ai_pipeline": res["ai_pipeline"],
        "model_comparison": res["validation"]["nowcast_backtest"].get("model_comparison"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Génère la page démo")
    ap.add_argument("--input", help="dataset de P1 (par défaut : data/processed/territorial_data.csv s'il existe)")
    ap.add_argument("--mock", action="store_true", help="démo complète sur données fictives (séries mensuelles)")
    ap.add_argument("--out", help="par défaut : demo/index.html, ou demo/demo_fictif.html avec --mock")
    args = ap.parse_args()
    if not args.mock and not args.input and REAL_DATA.exists():
        args.input = str(REAL_DATA)
    args.out = args.out or str(ROOT / "demo" / ("index.html" if args.input else "demo_fictif.html"))
    exposure = calibration = quality = None
    if args.input:
        panel, warnings = load_panel(args.input)
        policy = None
        here = Path(args.input).parent
        if (here / "exposure_data.csv").exists():
            exposure, calibration = exposure_from_p1(here / "exposure_data.csv")
        if (here / "data_quality_report.json").exists():
            quality = json.loads((here / "data_quality_report.json").read_text(encoding="utf-8"))
    else:
        panel, warnings = prepare_panel(generate_mock_panel())
        policy = POLICY
    data = build(panel, warnings, policy, exposure, calibration, quality)
    payload = json.dumps(data, ensure_ascii=False, default=_json_default, separators=(",", ":")).replace("</", "<\\/")
    template = (ROOT / "demo" / "template.html").read_text(encoding="utf-8")
    out = Path(args.out)
    html = template.replace("/*__DATA__*/null", payload)
    if not args.input:  # the fictitious demo is also served as a standalone page next to index.html
        html = ('<!doctype html>\n<html lang="fr">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<style>body{margin:0}</style>\n' + html + "\n</html>\n")
    out.write_text(html, encoding="utf-8")
    print(f"Démo écrite : {out} ({out.stat().st_size // 1024} Ko)")


if __name__ == "__main__":
    main()
