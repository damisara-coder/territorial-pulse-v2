"""Territory typology: groups territories with similar economic profiles.

Features = average component scores over the last 12 months + 12-month TPI
momentum. K-Means (k=3 by default) on standardised features; clusters are
then named by their average TPI: Moteurs > En transition > Fragiles.
"""
from __future__ import annotations

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from analytics.core.indicators import COMPONENTS
from analytics.core.scoring import PulseModel
from analytics.core.textfmt import frnum

LABELS = {
    3: ["Moteurs", "En transition", "Fragiles"],
    4: ["Moteurs", "En transition", "Fragiles", "En décrochage"],
}


PROFILE_NAMES = {  # (employment above average?, business above average?) when only these two are measured
    (True, True): "Pôles économiques",
    (True, False): "Emploi solide, peu d'entreprises",
    (False, True): "Entreprises denses, chômage élevé",
    (False, False): "Double fragilité",
}


def _profile_names(feats, order, measured, region_mean) -> dict:
    """Name clusters by their profile (sign of each measured component vs the regional mean),
    not by their average level: with 2-3 dimensions the groups describe a type of economy."""
    names, used = {}, {}
    for c in order:
        centre = feats.loc[feats["cluster"] == c, measured].mean() - region_mean[measured]
        if set(measured) == {"employment", "business"}:
            label = PROFILE_NAMES[(bool(centre["employment"] >= 0), bool(centre["business"] >= 0))]
        elif (centre >= 0).all():
            label = "Pôles économiques"
        elif (centre < 0).all():
            label = "Double fragilité"
        else:
            label = ("Fort en " + ", ".join(COMPONENTS[m]["label"].lower() for m in measured if centre[m] >= 0)
                     + ", faible en " + ", ".join(COMPONENTS[m]["label"].lower() for m in measured if centre[m] < 0))
        used[label] = used.get(label, 0) + 1
        names[c] = label if used[label] == 1 else f"{label} ({used[label]})"
    return names


def typology(model: PulseModel, k: int = 3, seed: int = 0) -> dict:
    s = model.scores
    last = model.latest_date
    window = s[s["date"] > last - pd.DateOffset(months=12)]
    feats = window.groupby("territory_id")[list(COMPONENTS) + ["pulse_score"]].mean()
    names = s.drop_duplicates("territory_id").set_index("territory_id")["territory_name"]
    tpi_now = s[s["date"] == last].set_index("territory_id")["pulse_score"]
    tpi_12 = s[s["date"] == last - pd.DateOffset(months=12)].set_index("territory_id")["pulse_score"]
    has_history = not tpi_12.empty
    feats["momentum_12m"] = (tpi_now - tpi_12).reindex(feats.index).fillna(0)
    measured = [c for c in COMPONENTS if feats[c].notna().any()]
    X = feats[measured + (["momentum_12m"] if has_history else [])].fillna(feats[measured].mean())
    Z = (X - X.mean()) / X.std(ddof=0).replace(0, 1)
    by_profile = not has_history and len(measured) <= 3  # one-year snapshot: few dimensions, no dynamics
    if by_profile:  # choose k by silhouette among 3 and 4 groups
        fits = {kk: KMeans(n_clusters=kk, n_init=20, random_state=seed).fit(Z.to_numpy()) for kk in (3, 4) if kk < len(Z)}
        k = max(fits, key=lambda kk: silhouette_score(Z.to_numpy(), fits[kk].labels_))
        km = fits[k]
    else:
        k = min(k, len(Z))
        km = KMeans(n_clusters=k, n_init=20, random_state=seed).fit(Z.to_numpy())
    feats["cluster"] = km.labels_
    order = feats.groupby("cluster")["pulse_score"].mean().sort_values(ascending=False).index
    region_mean = feats[list(COMPONENTS)].mean()
    if by_profile:
        name_of = _profile_names(feats, order, measured, region_mean)
    else:
        labels = LABELS.get(k, [f"Groupe {i + 1}" for i in range(k)])
        name_of = {c: labels[i] for i, c in enumerate(order)}

    groups = []
    for c in order:
        members = feats[feats["cluster"] == c]
        profile = (members[list(COMPONENTS)].mean() - region_mean).dropna()
        groups.append({
            "label": name_of[c],
            "territories": [names[t] for t in members.index],
            "territory_ids": list(members.index),
            "mean_tpi": round(float(members["pulse_score"].mean()), 1),
            "mean_momentum_12m": round(float(members["momentum_12m"].mean()), 1),
            "strength": COMPONENTS[profile.idxmax()]["label"],
            "weakness": COMPONENTS[profile.idxmin()]["label"],
            "profile_vs_region": {k_: round(float(v), 1) for k_, v in profile.items()},
        })
    sil = float(silhouette_score(Z.to_numpy(), km.labels_)) if 2 <= k < len(Z) else None
    by_label = {g["label"]: g for g in groups}
    explanations = {}
    for t in feats.index:
        own = (feats.loc[t, list(COMPONENTS)] - region_mean).dropna()
        g = by_label[name_of[feats.loc[t, "cluster"]]]
        others = [n for n in g["territories"] if n != names[t]]
        explanations[t] = (
            f"Classé « {g['label']} » par l'algorithme"
            + (f", avec {', '.join(others)}" if others else " (profil unique dans la région)")
            + (". Sur les 12 derniers mois, atout relatif :" if has_history else ". Atout relatif :") + f" {COMPONENTS[own.idxmax()]['label'].lower()} ({own.max():+.0f} vs moyenne) ;"
            + f" point le plus faible : {COMPONENTS[own.idxmin()]['label'].lower()} ({own.min():+.0f})"
            + (" ;" if has_history else ".")
            + (f" dynamique 12 mois {feats.loc[t, 'momentum_12m']:+.1f} pts." if has_history else "")
        )
        explanations[t] = frnum(explanations[t])
    return {
        "k": k,
        "silhouette": None if sil is None else round(sil, 3),
        "explanations": explanations,
        "labelling": "profil (signe de chaque composante vs la moyenne régionale), k choisi par silhouette" if by_profile else "niveau moyen de TPI",
        "method": "K-Means sur les scores moyens des composantes mesurées (12 derniers mois)"
                  + (" + dynamique 12 mois" if has_history else "") + ", variables standardisées",
        "features": measured + (["momentum_12m"] if has_history else []),
        "assignment": {t: name_of[c] for t, c in feats["cluster"].items()},
        "groups": groups,
    }
