"""Engine functions exposed as tools for a conversational assistant (option 2).

The language model never computes a number itself: it calls these tools, which
run the analytics engine, and cites what they return. This module has no LLM
dependency (it can be tested offline and plugged into any backend).

    tb = EngineToolbox.from_panel(panel)          # or EngineToolbox.mock()
    tb.call("simulate_changes", {"territory": "Chefchaouen", "changes": [...]})
    TOOL_SPECS                                    # JSON schemas (Claude tool-use format)
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

import pandas as pd

from analytics.analysis.comparison import compare
from analytics.core.indicators import INDICATORS
from analytics.core.loader import load_panel, prepare_panel
from analytics.core.scoring import PulseModel
from analytics.decision.budget_optimizer import optimise_budget
from analytics.decision.crash_test import CHANNELS, EXPOSURE, SCENARIOS, exposure_from_p1, run_scenario
from analytics.decision.simulator import goal_seek, what_if
from analytics.mock.generator import POLICY, generate_mock_panel
from analytics.models.nowcasting import apply_nowcast_to_scores, run_nowcast
from analytics.pipeline.run import TOURISM_POTENTIAL, run

INDICATOR_KEYS = list(INDICATORS)
CHANNEL_KEYS = list(CHANNELS)
SCENARIO_KEYS = list(SCENARIOS) + ["custom"]


def _obj(props: dict, required: list[str] | None = None) -> dict:
    # Strict tool use: every object closes its properties and lists them all as required.
    return {"type": "object", "properties": props, "required": required if required is not None else list(props),
            "additionalProperties": False}


TERRITORY = {"type": "string", "description": "Nom de la province, ex. « Chefchaouen » (voir list_territories)."}

TOOL_SPECS: list[dict] = [
    {
        "name": "list_territories",
        "description": "Liste les provinces avec leur TPI, leur rang et leur profil, pour la dernière période. À appeler d'abord si le nom d'une province est incertain.",
        "input_schema": _obj({}),
    },
    {
        "name": "get_territory_profile",
        "description": "Fiche complète d'une province : TPI, rang et intervalle de rang, composantes, tendance, profil (clustering), alertes, chômage estimé et son explication, exposition aux chocs extérieurs, recommandations avec leur règle.",
        "input_schema": _obj({"territory": TERRITORY}),
    },
    {
        "name": "compare_territories",
        "description": "Compare deux provinces et décompose l'écart de TPI par composante (contributions qui s'additionnent).",
        "input_schema": _obj({"territory_a": TERRITORY, "territory_b": TERRITORY}),
    },
    {
        "name": "simulate_changes",
        "description": "Simulateur « Et si ? » : effet sur le TPI et le rang d'une variation relative d'un ou plusieurs indicateurs (ex. +10 % de nuitées = 10). Simulation mécanique de l'indice, pas une prévision causale.",
        "input_schema": _obj({
            "territory": TERRITORY,
            "changes": {"type": "array", "items": _obj({
                "indicator": {"type": "string", "enum": INDICATOR_KEYS},
                "change_pct": {"type": "number", "description": "Variation relative en %, ex. -10 pour -10 %."},
            })},
        }),
    },
    {
        "name": "find_best_lever",
        "description": "Simulateur inverse : pour gagner N points de TPI, quelle variation minimale de chaque indicateur faut-il, et quel est le levier le plus facile ?",
        "input_schema": _obj({"territory": TERRITORY, "target_gain_points": {"type": "number"}}),
    },
    {
        "name": "run_crash_test",
        "description": "Crash-test géopolitique : effet d'un choc extérieur sur le TPI de chaque province. Utiliser un scénario prédéfini, ou 'custom' avec des chocs par canal (en %, ex. -25).",
        "input_schema": _obj({
            "scenario": {"type": "string", "enum": SCENARIO_KEYS},
            "custom_shocks": {"type": "array", "description": "Vide sauf si scenario = 'custom'.", "items": _obj({
                "channel": {"type": "string", "enum": CHANNEL_KEYS},
                "shock_pct": {"type": "number"},
            })},
        }),
    },
    {
        "name": "optimise_budget",
        "description": "Optimiseur de budget : répartit une enveloppe (en millions de dirhams) entre provinces et leviers ; equity de 0 (efficacité pure) à 5 (priorité forte aux provinces en retard). Compare au saupoudrage et au prorata de population.",
        "input_schema": _obj({"budget_mdh": {"type": "number"}, "equity": {"type": "number"}}),
    },
    {
        "name": "get_alerts",
        "description": "Alertes actives (décrochage, déclin, dégradation multiple, choc, accélération) avec la règle et les chiffres.",
        "input_schema": _obj({}),
    },
    {
        "name": "get_methodology",
        "description": "Formule de l'indice, poids, sources, limites, preuves de validation (nowcast, stabilité des poids, rejeu des alertes) et statut des données (réelles ou fictives).",
        "input_schema": _obj({}),
    },
]


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return "".join(ch for ch in s if ch.isalnum())


class EngineToolbox:
    def __init__(self, panel: pd.DataFrame, policy: dict | None = None, exposure: dict | None = None,
                 calibration: dict | None = None, quality: dict | None = None):
        self.panel = panel
        self.exposure = exposure or EXPOSURE
        self.model = PulseModel().fit(panel)
        apply_nowcast_to_scores(self.model, run_nowcast(panel))
        self.result = run(panel, None, policy, exposure, calibration, quality)
        self.by_id = {t["territory_id"]: t for t in self.result["territories"]}
        self._names = {_norm(t["territory_name"]): t["territory_id"] for t in self.result["territories"]}

    @classmethod
    def from_panel(cls, panel: pd.DataFrame, policy: dict | None = None) -> "EngineToolbox":
        return cls(panel, policy)

    @classmethod
    def from_p1(cls, folder: str | Path = "data/processed") -> "EngineToolbox":
        """Real data: P1's territorial_data.csv, plus exposure_data.csv and data_quality_report.json if present."""
        folder = Path(folder)
        panel, _ = load_panel(folder / "territorial_data.csv")
        exposure = calibration = quality = None
        if (folder / "exposure_data.csv").exists():
            exposure, calibration = exposure_from_p1(folder / "exposure_data.csv")
        if (folder / "data_quality_report.json").exists():
            quality = json.loads((folder / "data_quality_report.json").read_text(encoding="utf-8"))
        return cls(panel, None, exposure, calibration, quality)

    @classmethod
    def mock(cls) -> "EngineToolbox":
        panel, _ = prepare_panel(generate_mock_panel())
        return cls(panel, POLICY)

    # ------------------------------------------------------------ helpers
    def _tid(self, name: str) -> str:
        key = _norm(name or "")
        if key in self._names:
            return self._names[key]
        hits = [tid for n, tid in self._names.items() if key and (key in n or n in key)]
        if len(hits) == 1:
            return hits[0]
        raise ValueError(f"Province inconnue : « {name} ». Provinces : " + ", ".join(t["territory_name"] for t in self.result["territories"]))

    def _meta(self) -> dict:
        m = self.result["meta"]
        return {"periode": m["latest_period"], "donnees_fictives": m["is_synthetic"], "mode_donnees": m["data_mode"],
                "avertissement_indice": m.get("index_notice"),
                "indisponible": [k for k, ok in m.get("capabilities", {}).items() if not ok]}

    # -------------------------------------------------------------- tools
    def list_territories(self) -> dict:
        return {**self._meta(), "territories": [
            {"name": t["territory_name"], "tpi": t["pulse_score"], "rank": t["rank"], "rank_interval": t["rank_interval"],
             "profile": t["typology"], "trend_3m": t["trend"]["variation"]} for t in self.result["territories"]]}

    def get_territory_profile(self, territory: str) -> dict:
        t = self.by_id[self._tid(territory)]
        keep = ["territory_name", "pulse_score", "rank", "rank_interval", "gap_to_regional_mean", "scores", "trend",
                "typology", "typology_explanation", "alerts", "investment_priority", "geopolitical_exposure",
                "lever_to_gain_5pts", "recommendations", "narrative", "stale_indicators"]
        out = {k: t.get(k) for k in keep}
        if t["nowcast"]:
            last = t["nowcast"][-1]
            out["nowcast"] = {k: last[k] for k in ("date", "value", "low", "high", "last_official", "contributions", "explanation")}
        return {**self._meta(), **out}

    def compare_territories(self, territory_a: str, territory_b: str) -> dict:
        return {**self._meta(), **compare(self.model, self._tid(territory_a), self._tid(territory_b))}

    def simulate_changes(self, territory: str, changes: list[dict]) -> dict:
        ch = {c["indicator"]: max(float(c["change_pct"]), -90.0) / 100 for c in changes}
        return {**self._meta(), **what_if(self.model, self._tid(territory), ch)}

    def find_best_lever(self, territory: str, target_gain_points: float) -> dict:
        tid = self._tid(territory)
        cur = self.by_id[tid]["pulse_score"]
        levers = [goal_seek(self.model, tid, k, min(100.0, cur + float(target_gain_points))) for k in self.model.indicators]
        ok = sorted([lv for lv in levers if lv["reachable"]], key=lambda lv: abs(lv["required_change_pct"]))
        return {**self._meta(), "current_tpi": cur, "target_tpi": min(100.0, cur + float(target_gain_points)),
                "best_lever": ok[0] if ok else None, "all_reachable_levers": ok,
                "not_reachable_alone": [lv["indicator"] for lv in levers if not lv["reachable"]]}

    def run_crash_test(self, scenario: str, custom_shocks: list[dict]) -> dict:
        if scenario == "custom":
            shocks = {c["channel"]: float(c["shock_pct"]) / 100 for c in custom_shocks}
            label = "Scénario personnalisé"
        else:
            shocks, label = SCENARIOS[scenario]["shocks"], SCENARIOS[scenario]["label"]
        rows = run_scenario(self.model, shocks, self.exposure)
        return {**self._meta(), "scenario": label, "shocks_pct": {k: v * 100 for k, v in shocks.items()},
                "territories": [{k: r[k] for k in ("territory_name", "tpi_before", "tpi_after", "delta", "rank_before", "rank_after", "main_channel")} for r in rows],
                "caveat": "Expositions et élasticités : hypothèses documentées à calibrer. Simulation, pas prévision."}

    def optimise_budget(self, budget_mdh: float, equity: float) -> dict:
        r = optimise_budget(self.model, self.panel, max(0.0, float(budget_mdh)), min(max(float(equity), 0.0), 5.0),
                            tourism_potential=TOURISM_POTENTIAL)
        return {**self._meta(), **{k: r[k] for k in ("budget_mdh", "equity", "territories", "by_lever_total", "metrics",
                                                     "uplift_vs_best_naive_pct", "reading", "caveat")}}

    def get_alerts(self) -> dict:
        return {**self._meta(), "alerts": self.result["alerts"]}

    def get_methodology(self) -> dict:
        v = self.result["validation"]
        return {**self._meta(), "formula": self.result["methodology"]["formula"],
                "weights": self.result["methodology"]["weights"],
                "indicators": self.result["methodology"]["indicators"],
                "nowcast_backtest": v["nowcast_backtest"].get("backtest"),
                "model_comparison": v["nowcast_backtest"].get("model_comparison"),
                "weights_robustness": v["weight_sensitivity"]["summary"],
                "alerts_backtest_peak": v["alerts_backtest"].get("peak_month"),
                "ai_pipeline": self.result["ai_pipeline"]}

    # ------------------------------------------------------------ dispatch
    def call(self, name: str, args: dict) -> dict:
        if name not in {t["name"] for t in TOOL_SPECS}:
            raise ValueError(f"Outil inconnu : {name}")
        return getattr(self, name)(**(args or {}))

    def call_json(self, name: str, args: dict) -> tuple[str, bool]:
        """Returns (json_text, is_error) ready to be sent back as a tool result."""
        try:
            return json.dumps(self.call(name, args), ensure_ascii=False, default=str), False
        except Exception as exc:  # the model gets the error and can correct its call
            return json.dumps({"error": str(exc)}, ensure_ascii=False), True
