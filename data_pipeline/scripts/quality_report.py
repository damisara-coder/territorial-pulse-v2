"""Etape de controle qualite : produit data/processed/data_quality_report.json.

Usage :
    python -m data_pipeline.scripts.quality_report

Regle 5 : rien n'est supprime en silence. Doublons, valeurs manquantes et
valeurs aberrantes sont CONSERVES dans les donnees et SIGNALES ici.

Le rapport contient aussi un controle d'additivite : la somme des 8 provinces
est comparee au total regional publie par la meme source. Un ecart ne declenche
aucune correction automatique — il est signale, charge a l'humain de trancher.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config
from .transform import dernier_fichier, lire_csv, province_depuis_zone, valeur_numerique

# Raisons documentees des lacunes connues (regle 1 : la lacune est expliquee).
RAISONS_MANQUANTES: dict[str, str] = {
    "unemployment_rate": (
        "Export du portail plafonne a 10 000 lignes, saturees par le niveau "
        "communal : aucune ligne provinciale de la region n'y figure. Un export "
        "filtre par region est necessaire. Aucune valeur n'est estimee."
    ),
    "tourism_activity": (
        "L'Observatoire du Tourisme publie a la maille 'destination touristique', "
        "pas 'province', et uniquement en PDF. Plusieurs provinces de la region "
        "n'y figurent pas du tout."
    ),
    "night_lights": (
        "Le telechargement des composites VIIRS exige un compte EOG "
        "(redirection OAuth verifiee le 2026-11-30). Acces non encore obtenu."
    ),
}


def charger_dataset() -> dict:
    chemin = config.PROCESSED_DIR / "territorial_data.json"
    if not chemin.exists():
        raise SystemExit(
            "territorial_data.json absent : lancer d'abord "
            "python -m data_pipeline.scripts.transform"
        )
    return json.loads(chemin.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Controles
# ---------------------------------------------------------------------------


def calculer_couverture(territoires: list[dict]) -> dict:
    attendus = len(config.TERRITORIES) * len(config.INDICATOR_KEYS)
    remplies = 0
    par_indicateur: dict[str, dict] = {}
    for cle in config.INDICATOR_KEYS:
        n = sum(1 for t in territoires if t["indicators"].get(cle) is not None)
        remplies += n
        par_indicateur[cle] = {
            "remplis": n,
            "attendus": len(config.TERRITORIES),
            "taux": round(n / len(config.TERRITORIES), 4),
        }
    return {
        "territories_expected": len(config.TERRITORIES),
        "territories_present": len(territoires),
        "indicators_expected": len(config.INDICATOR_KEYS),
        "cells_expected": attendus,
        "cells_filled": remplies,
        "completeness_rate": round(remplies / attendus, 4) if attendus else 0.0,
        "by_indicator": par_indicateur,
    }


def lister_manquants(territoires: list[dict]) -> list[dict]:
    manquants = []
    for t in territoires:
        for cle in config.INDICATOR_KEYS:
            if t["indicators"].get(cle) is None:
                manquants.append(
                    {
                        "territory_id": t["territory_id"],
                        "territory_name": t["territory_name"],
                        "indicator": cle,
                        "reason": RAISONS_MANQUANTES.get(cle, "Non documentee"),
                        "sources_searched": [
                            s for s, m in config.SOURCES_CATALOG.items()
                            if cle in m.get("indicateurs", [])
                        ],
                        "action": "laisse vide (NaN) — aucune estimation",
                    }
                )
    return manquants


def detecter_doublons(territoires: list[dict]) -> list[dict]:
    vus: dict[tuple, int] = {}
    for t in territoires:
        cle = (t["territory_id"], t["year"])
        vus[cle] = vus.get(cle, 0) + 1
    return [
        {
            "key": list(k),
            "occurrences": n,
            "resolution": "aucune ligne supprimee",
            "action": "signale (regle 5)",
        }
        for k, n in vus.items()
        if n > 1
    ]


def detecter_aberrantes(territoires: list[dict]) -> list[dict]:
    """Methode IQR x1.5, appliquee indicateur par indicateur.

    Avec seulement 8 observations, l'IQR est fragile : une vraie metropole
    comme Tanger-Assilah sortira des bornes sans etre une erreur. Les valeurs
    sont donc CONSERVEES et seulement marquees pour verification humaine.
    """
    aberrantes = []
    for cle in config.INDICATOR_KEYS:
        valeurs = [
            (t["territory_id"], t["indicators"][cle])
            for t in territoires
            if t["indicators"].get(cle) is not None
        ]
        if len(valeurs) < 4:
            continue
        triees = sorted(v for _, v in valeurs)
        n = len(triees)
        q1 = triees[n // 4]
        q3 = triees[(3 * n) // 4 - 1 if (3 * n) % 4 == 0 else (3 * n) // 4]
        iqr = q3 - q1
        bas, haut = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        for tid, val in valeurs:
            if val < bas or val > haut:
                aberrantes.append(
                    {
                        "territory_id": tid,
                        "indicator": cle,
                        "value": val,
                        "method": "IQR x1.5",
                        "bounds": [round(bas, 4), round(haut, 4)],
                        "interpretation": (
                            "Ecart statistique sur 8 observations seulement. "
                            "Peut refleter une realite (metropole) plutot qu'une erreur. "
                            "A verifier manuellement."
                        ),
                        "action": "conserve et marque",
                    }
                )
    return aberrantes


def verifier_types_et_domaines(territoires: list[dict]) -> tuple[list[dict], list[dict]]:
    types, domaines = [], []
    for t in territoires:
        for cle in config.INDICATOR_KEYS:
            val = t["indicators"].get(cle)
            if val is None:
                continue
            attendu = config.INDICATOR_TYPES[cle]
            if attendu == "int" and not isinstance(val, int):
                types.append(
                    {"territory_id": t["territory_id"], "indicator": cle,
                     "expected": "int", "found": type(val).__name__, "value": val}
                )
            if attendu == "float" and not isinstance(val, (int, float)):
                types.append(
                    {"territory_id": t["territory_id"], "indicator": cle,
                     "expected": "float", "found": type(val).__name__, "value": val}
                )
            bas, haut = config.INDICATOR_RANGES[cle]
            if (bas is not None and val < bas) or (haut is not None and val > haut):
                domaines.append(
                    {"territory_id": t["territory_id"], "indicator": cle,
                     "value": val, "allowed": [bas, haut],
                     "action": "conserve et signale"}
                )
    return types, domaines


def controle_additivite(territoires: list[dict]) -> list[dict]:
    """Compare la somme des provinces au total regional de la meme source."""
    controles = []

    # Population
    chemin = dernier_fichier("HCP-RGPH-2024-POP")
    if chemin is not None:
        total_region = None
        for ligne in lire_csv(chemin):
            if (
                ligne.get("Zone", "").strip() == config.REGION_LABEL_HCP
                and ligne.get("Milieu") == "Ensemble"
                and ligne.get("Sexe") == "Ensemble"
                and ligne.get("Titre de l'indicateur") == config.POPULATION_INDICATOR_LABEL
            ):
                total_region = valeur_numerique(ligne.get("Valeurs de l'indicateur"))
                break
        somme = sum(
            t["indicators"]["population"]
            for t in territoires
            if t["indicators"].get("population") is not None
        )
        controles.append(_fiche_additivite("population", somme, total_region))

    # Etablissements
    chemin = dernier_fichier("HCP-CEE-2024")
    if chemin is not None:
        cible = config.normalize(config.ESTABLISHMENT_TYPE_LABEL)
        total_region = None
        for ligne in lire_csv(chemin):
            if ligne.get("Zone", "").strip() != config.REGION_LABEL_HCP:
                continue
            if config.normalize((ligne.get("Type d'établissement") or "").strip()) != cible:
                continue
            total_region = valeur_numerique(ligne.get("Nombre des établissements"))
            break
        somme = sum(
            t["indicators"]["establishment_count"]
            for t in territoires
            if t["indicators"].get("establishment_count") is not None
        )
        controles.append(_fiche_additivite("establishment_count", somme, total_region))

    return controles


def _fiche_additivite(indicateur: str, somme: float, total_region: float | None) -> dict:
    if total_region is None:
        return {
            "indicator": indicateur,
            "sum_of_provinces": somme,
            "region_total_published": None,
            "status": "warn",
            "comment": "Total regional introuvable dans le fichier source.",
        }
    ecart = somme - total_region
    return {
        "indicator": indicateur,
        "sum_of_provinces": somme,
        "region_total_published": total_region,
        "difference": round(ecart, 4),
        "relative_difference": round(ecart / total_region, 6) if total_region else None,
        "status": "pass" if abs(ecart) < 1 else "warn",
        "comment": (
            "La somme des 8 provinces egale le total regional publie."
            if abs(ecart) < 1
            else "Ecart entre la somme des provinces et le total regional. "
                 "Aucune correction automatique : a verifier a la main."
        ),
    }


def executer_checks(territoires: list[dict], couverture: dict,
                    doublons: list, types: list, domaines: list) -> list[dict]:
    ids_attendus = {t["territory_id"] for t in config.TERRITORIES}
    ids_presents = {t["territory_id"] for t in territoires}

    cles_coherentes = all(
        list(t["indicators"].keys()) == config.INDICATOR_KEYS
        and list(t["sources"].keys()) == config.INDICATOR_KEYS
        and list(t["indicator_years"].keys()) == config.INDICATOR_KEYS
        for t in territoires
    )

    sources_ok = all(
        (t["sources"][c] is not None and t["indicator_years"][c] is not None)
        if t["indicators"][c] is not None
        else (t["sources"][c] is None and t["indicator_years"][c] is None)
        for t in territoires
        for c in config.INDICATOR_KEYS
    )

    csv_ok, csv_detail = _verifier_csv(territoires)

    checks = [
        ("C01", "Cle (territory_id, year) unique", not doublons),
        ("C02", "8 territoires de la region presents", ids_presents == ids_attendus),
        ("C03", "Memes cles d'indicateurs partout", cles_coherentes),
        ("C04", "Types conformes au dictionnaire", not types),
        ("C05", "Domaines de valeurs respectes", not domaines),
        ("C06", "Toute valeur non nulle a une source et une annee", sources_ok),
        ("C07", "CSV et JSON strictement coherents", csv_ok),
        ("C08", "Aucune donnee fictive hors data/mock/", _verifier_non_mock()),
    ]
    resultat = [
        {"id": i, "description": d, "status": "pass" if ok else "fail"}
        for i, d, ok in checks
    ]
    if not csv_ok:
        resultat[6]["detail"] = csv_detail
    return resultat


def _verifier_csv(territoires: list[dict]) -> tuple[bool, str]:
    chemin = config.PROCESSED_DIR / "territorial_data.csv"
    if not chemin.exists():
        return False, "territorial_data.csv absent"
    with chemin.open(encoding="utf-8", newline="") as fh:
        lignes = list(csv.DictReader(fh))
    if len(lignes) != len(territoires):
        return False, f"{len(lignes)} lignes CSV contre {len(territoires)} territoires JSON"
    index = {t["territory_id"]: t for t in territoires}
    for ligne in lignes:
        t = index.get(ligne["territory_id"])
        if t is None:
            return False, f"territory_id inconnu dans le CSV : {ligne['territory_id']}"
        for cle in config.INDICATOR_KEYS:
            attendu = t["indicators"][cle]
            trouve = ligne[cle]
            if attendu is None:
                if trouve != "":
                    return False, f"{ligne['territory_id']}/{cle} : vide en JSON, rempli en CSV"
            else:
                if trouve == "" or abs(float(trouve) - float(attendu)) > 1e-6:
                    return False, f"{ligne['territory_id']}/{cle} : {trouve} contre {attendu}"
    return True, ""


def _verifier_non_mock() -> bool:
    """Aucun fichier de data/processed/ ne doit etre marque fictif."""
    for chemin in config.PROCESSED_DIR.glob("*.json"):
        try:
            contenu = json.loads(chemin.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(contenu, dict) and contenu.get("metadata", {}).get("is_mock"):
            return False
        if isinstance(contenu, dict) and "MOCK" in json.dumps(contenu.get("sources", {})):
            return False
    return True


# ---------------------------------------------------------------------------


def main() -> int:
    print("=" * 72)
    print("CONTROLE QUALITE")
    print("=" * 72)

    dataset = charger_dataset()
    territoires = dataset["territories"]

    couverture = calculer_couverture(territoires)
    manquants = lister_manquants(territoires)
    doublons = detecter_doublons(territoires)
    aberrantes = detecter_aberrantes(territoires)
    types, domaines = verifier_types_et_domaines(territoires)
    additivite = controle_additivite(territoires)
    checks = executer_checks(territoires, couverture, doublons, types, domaines)

    avertissements = []
    for cle, info in couverture["by_indicator"].items():
        if info["remplis"] == 0:
            avertissements.append(
                f"{cle} : aucune valeur. Colonne entierement vide dans les livrables."
            )
    for ctrl in additivite:
        if ctrl["status"] != "pass":
            avertissements.append(f"{ctrl['indicator']} : {ctrl['comment']}")

    rapport = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pipeline_version": config.PIPELINE_VERSION,
        "dataset_version": config.DATASET_VERSION,
        "contract_version": config.CONTRACT_VERSION,
        "coverage": couverture,
        "missing": manquants,
        "duplicates": doublons,
        "outliers": aberrantes,
        "type_violations": types,
        "range_violations": domaines,
        "additivity_checks": additivite,
        "geo_level_mismatches": [
            {
                "indicator": "tourism_activity",
                "requested_level": "province",
                "available_level": "destination touristique",
                "action": "valeurs provinciales laissees vides",
            }
        ],
        "sources_used": sorted(
            {
                t["sources"][c]
                for t in territoires
                for c in config.INDICATOR_KEYS
                if t["sources"][c]
            }
        ),
        "checks": checks,
        "warnings": avertissements,
    }

    chemin = config.PROCESSED_DIR / "data_quality_report.json"
    chemin.write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    taux = couverture["completeness_rate"]
    print(f"  Completude : {couverture['cells_filled']}/{couverture['cells_expected']} "
          f"cellules ({taux:.0%})")
    for cle, info in couverture["by_indicator"].items():
        etat = "OK " if info["remplis"] == info["attendus"] else "VIDE" if info["remplis"] == 0 else "PART"
        print(f"    [{etat}] {cle:22s} {info['remplis']}/{info['attendus']}")
    print(f"  Manquants signales : {len(manquants)}")
    print(f"  Doublons           : {len(doublons)}")
    print(f"  Valeurs aberrantes : {len(aberrantes)}")
    print("  Controles :")
    for c in checks:
        print(f"    [{c['status'].upper():4s}] {c['id']} {c['description']}")
    print("  Additivite :")
    for a in additivite:
        print(f"    [{a['status'].upper():4s}] {a['indicator']} : somme={a['sum_of_provinces']} "
              f"total_region={a['region_total_published']}")
    print("-" * 72)
    print(f"  ecrit : {chemin.relative_to(config.ROOT)}")

    return 0 if all(c["status"] == "pass" for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
