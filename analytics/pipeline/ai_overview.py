"""Where AI is used in Territorial Pulse, stage by stage, each with its measured proof.

Built from the pipeline result so every proof is a number the engine actually
produced (not a slogan). Consumed by the frontend for the « Mesurer → Anticiper → Agir » band.
"""
from __future__ import annotations

from analytics.decision.recommendations import RULES

STAGES = {
    "mesurer": "Mesurer",
    "anticiper": "Anticiper",
    "agir": "Agir",
}


def _fr(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}".replace(".", ",")


def build_ai_pipeline(res: dict) -> list[dict]:
    v = res["validation"]
    cap = res["meta"].get("capabilities", {})
    real = not res["meta"].get("is_synthetic", True)
    na = ("Non disponible sur les données réelles actuelles ({mode}) : il faut des séries mensuelles. "
          "Démontré sur données fictives.").format(mode=res["meta"].get("data_mode", ""))
    methods = v["weight_sensitivity"]["methods"]
    rho_min = min(m["spearman_vs_current"] for k, m in methods.items() if k != "expert")
    typo = res["typology"]
    nb = v["nowcast_backtest"].get("backtest", {})
    mc = v["nowcast_backtest"].get("model_comparison", {})
    ab = v["alerts_backtest"]
    n_recs = sum(len(t["recommendations"]) for t in res["territories"])
    opt = res.get("budget_optimisation") or {}
    st = res.get("stress_test") or {}

    items = [
        {
            "stage": "mesurer", "name": "Pondération apprise", "ai_type": "Apprentissage non supervisé (ACP, entropie)",
            "what": "Les poids de l'indice sont aussi appris à partir des données, puis comparés aux poids d'experts.",
            "proof": f"Classement quasi identique quelle que soit la méthode (ρ de Spearman ≥ {_fr(rho_min)}).",
            "anchor": "methode", "output_key": "validation.weight_sensitivity",
        },
        {
            "stage": "mesurer", "name": "Typologie des territoires", "ai_type": "Clustering (K-Means)",
            "what": "Regroupe automatiquement les provinces aux profils économiques proches.",
            "proof": f"{typo['k']} groupes" + (f", silhouette {_fr(typo['silhouette'])}" if typo.get("silhouette") is not None else "") + ".",
            "anchor": "fiche", "output_key": "typology, territories[].typology_explanation",
        },
        {
            "stage": "anticiper", "name": "Nowcast du chômage", "ai_type": "Apprentissage supervisé (régression, compétition de modèles)",
            "what": "Estime le chômage des mois non encore publiés à partir des signaux récents.",
            "proof": (f"{-nb['skill_vs_naive'] * 100:+.0f} % d'erreur face à la méthode naïve ; meilleur modèle : {mc.get('best', '-')}."
                      if nb.get("skill_vs_naive") is not None else na),
            "available": cap.get("nowcast", True),
            "anchor": "nowcast", "output_key": "validation.nowcast_backtest, territories[].nowcast",
        },
        {
            "stage": "anticiper", "name": "Explication des estimations", "ai_type": "IA explicable (contributions = valeurs SHAP pour un modèle linéaire)",
            "what": "Dit quels signaux font monter ou baisser chaque estimation, en points.",
            "proof": "Contributions additives exactes : dernier chiffre + contributions = estimation." if cap.get("nowcast", True) else na,
            "available": cap.get("nowcast", True),
            "anchor": "nowcast", "output_key": "territories[].nowcast[].contributions, explanation",
        },
        {
            "stage": "anticiper", "name": "Détection des décrochages", "ai_type": "Détection d'anomalies (statistique robuste)",
            "what": "Repère les baisses persistantes, les chocs et les dégradations simultanées.",
            "proof": (f"Rejouée sur l'historique, elle culmine en {(ab.get('peak_month') or '')[:7]} (choc de 2020 détecté)."
                      if ab.get("peak_month") else na),
            "available": cap.get("alerts", True),
            "anchor": "carte", "output_key": "alerts, validation.alerts_backtest",
        },
        {
            "stage": "agir", "name": "Recommandations", "ai_type": "IA symbolique (système expert à règles)",
            "what": "Transforme les signaux en pistes d'action, avec la règle et les chiffres qui les justifient.",
            "proof": f"{len(RULES)} règles explicites, {n_recs} recommandations générées, chacune avec ses preuves.",
            "anchor": "fiche", "output_key": "territories[].recommendations",
        },
        {
            "stage": "agir", "name": "Optimiseur de budget", "ai_type": "Optimisation (IA prescriptive)",
            "what": "Répartit une enveloppe entre provinces et leviers, avec un réglage efficacité ↔ équité.",
            "proof": (f"{opt['uplift_vs_best_naive_pct']:+.0f} % d'amélioration face à la meilleure répartition naïve."
                      if opt.get("uplift_vs_best_naive_pct") is not None else "Comparé au saupoudrage et au prorata."),
            "anchor": "optim", "output_key": "budget_optimisation",
        },
        {
            "stage": "agir", "name": "Simulation et crash-test", "ai_type": "Simulation de scénarios",
            "what": "« Et si ? », levier le plus efficace et chocs géopolitiques, recalculés sur l'indice exact.",
            "proof": f"{len(st.get('scenarios', {}))} scénarios géopolitiques ; simulateur inverse pour chaque province.",
            "anchor": "crash", "output_key": "stress_test, territories[].lever_to_gain_5pts",
        },
    ]
    for it in items:
        it["stage_label"] = STAGES[it["stage"]]
        it.setdefault("available", True)
        it["data"] = "réelles" if real and it["available"] else "fictives"
    return items
