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
from .transform import dernier_fichier, lire_csv, valeur_numerique

# Raisons documentees des lacunes connues (regle 1 : la lacune est expliquee).
RAISONS_MANQUANTES: dict[str, str] = {
    "unemployment_rate": (
        "Valeur absente du fichier brut pour ce territoire. Aucune estimation "
        "n'est produite en remplacement."
    ),
    "tourism_activity": (
        "Territoire absent de la source : les nuitees sont publiees par "
        "'destination touristique' et non par province. Sur les 12 destinations "
        "du Maroc listees, une seule appartient a la region. Les publications de "
        "l'Observatoire du Tourisme, qui seraient plus completes, exigent un compte."
    ),
    "night_lights": (
        "L'Earth Observation Group reserve ses composites aux abonnes payants "
        "depuis le 1er juin 2026. La voie retenue passe desormais par Google "
        "Earth Engine, qui heberge le meme produit : lancer le script "
        "data_pipeline/earthengine/viirs_zonal.js dans leur editeur, puis "
        "'python -m data_pipeline.scripts.extract_viirs_gee'. En attente de "
        "l'export."
    ),
}


# Precautions d'interpretation propres a chaque indicateur (regle 8).
# Elles ne dependent pas des donnees : ce sont des proprietes de la mesure.
PRECAUTIONS: dict[str, list[str]] = {
    "unemployment_rate": [
        "Taux issu du RECENSEMENT, pas de l'Enquete sur la Main-d'oeuvre (EMO). "
        "Les deux mesures officielles different par construction : definition, "
        "methode et periode. Nommer la mesure affichee.",
    ],
    "population": [
        "Population MUNICIPALE. Le RGPH publie aussi une population LEGALE, "
        "differente. Ne pas melanger les deux dans un meme ecran.",
    ],
    "establishment_count": [
        "Etablissements a but lucratif uniquement. Exclut les services publics.",
    ],
    "tourism_activity": [
        "Etablissements d'hebergement CLASSES uniquement : exclut locations entre "
        "particuliers, maisons d'hotes non classees et hebergement informel. "
        "Sous-estime structurellement les zones rurales.",
        "Publie par 'destination touristique', pas par province.",
    ],
    "night_lights": [
        "SIGNAL INDIRECT, pas une mesure economique. Sensible a l'eclairage public "
        "(decision politique), aux zones portuaires, a la couverture nuageuse et au "
        "passage au LED, qui fait baisser la radiance SANS baisse d'activite.",
        "A lire comme une tendance relative, jamais comme un niveau absolu ni comme "
        "un substitut de PIB local.",
        "C'est une MOYENNE par unite de surface, donc une DENSITE d'eclairage, pas "
        "une quantite. Un petit territoire tres urbain (M'diq-Fnideq, 1 475 pixels) "
        "sort aussi haut qu'une grande prefecture (Tanger-Assilah, 6 113 pixels), et "
        "une province etendue dont la ville est noyee dans la campagne sort bas "
        "(Tetouan, 11 310 pixels). Ne pas lire ce classement comme un classement de "
        "poids economique.",
        "Mesure sur les 8 territoires : la moyenne correle a +0,45 avec la "
        "population, le total (moyenne x pixels) a +0,88. Pour une lecture en "
        "'masse economique', c'est le total qu'il faudrait, et il se recalcule a "
        "partir du nombre de pixels conserve dans la fiche de provenance.",
    ],
}


def guidance_affichage(territoires: list[dict], couverture: dict) -> dict:
    """Consignes d'affichage, lisibles par le code.

    Le frontend ne devrait pas avoir a relire la documentation pour eviter les
    contresens. Ce bloc enonce, indicateur par indicateur, ce que l'interface
    doit montrer. Il est recalcule a chaque execution : si la couverture
    s'ameliore, les consignes se reduisent d'elles-memes.
    """
    consignes = {}
    for cle in config.INDICATOR_KEYS:
        infos = couverture["by_indicator"][cle]
        annees = sorted({
            t["indicator_years"][cle]
            for t in territoires
            if t["indicator_years"].get(cle) is not None
        })
        partielle = 0 < infos["remplis"] < infos["attendus"]
        decalage = [a for a in annees if a != config.REFERENCE_YEAR]

        notes = list(PRECAUTIONS.get(cle, []))
        if partielle:
            notes.append(
                f"Couverture partielle : {infos['remplis']} territoire(s) sur "
                f"{infos['attendus']}. Une carte doit distinguer visuellement "
                "'non mesure' de 'faible'."
            )
        if decalage:
            notes.append(
                f"Millesime {', '.join(str(a) for a in decalage)}, different de "
                f"l'annee de reference {config.REFERENCE_YEAR}. L'annee DOIT etre "
                "affichee a cote de la valeur."
            )

        consignes[cle] = {
            "coverage": f"{infos['remplis']}/{infos['attendus']}",
            "years_present": annees,
            "blank_means": "non mesure — surtout pas zero",
            "show_year_required": bool(decalage),
            "partial_coverage": partielle,
            "notes": notes,
        }
    return consignes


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


def valeur_regionale(extraction: dict) -> float | None:
    """Valeur publiee pour la region entiere (ligne ou la province est vide)."""
    chemin = dernier_fichier(extraction["source_id"], extraction.get("file_glob"))
    if chemin is None:
        return None
    colonne_province = extraction["columns"]["province"]
    for ligne in lire_csv(chemin):
        if (ligne.get(colonne_province) or "").strip():
            continue  # ligne provinciale
        return valeur_numerique(ligne.get(config.VALUE_LABEL))
    return None


def controle_coherence(territoires: list[dict]) -> list[dict]:
    """Confronte les valeurs provinciales au chiffre regional de la meme source.

    Deux controles differents selon la nature de l'indicateur :

    * **additif** (population, nombre d'etablissements) — la somme des 8
      provinces doit egaler le total regional publie ;
    * **non additif** (un taux) — une somme n'aurait aucun sens. On verifie a
      la place que la valeur regionale tombe entre le minimum et le maximum
      provincial, ce qui est une propriete obligatoire d'une moyenne ponderee.

    Aucun ecart ne declenche de correction automatique : il est signale, charge
    a l'humain de trancher (regle 5).
    """
    from .transform import toutes_les_extractions

    controles = []
    for extraction in toutes_les_extractions():
        cle = extraction["indicator_key"]
        valeurs = [
            t["indicators"][cle]
            for t in territoires
            if t["indicators"].get(cle) is not None
        ]
        if not valeurs:
            continue
        if not extraction.get("region_row", True):
            # La source ne publie aucun chiffre regional : il n'y a rien a
            # confronter. On le dit, plutot que d'emettre un avertissement
            # trompeur a chaque execution.
            controles.append({
                "indicator": cle,
                "type": "aucun",
                "status": "skipped",
                "comment": "La source ne publie pas de total regional : "
                           "aucune confrontation possible.",
            })
            continue
        reference = valeur_regionale(extraction)

        if extraction.get("additive", False):
            controles.append(_controle_somme(cle, sum(valeurs), reference))
        else:
            controles.append(_controle_encadrement(cle, valeurs, reference))
    return controles


def _controle_somme(indicateur: str, somme: float, total_region: float | None) -> dict:
    if total_region is None:
        return {
            "indicator": indicateur, "type": "somme",
            "sum_of_provinces": somme, "region_value_published": None,
            "status": "warn",
            "comment": "Chiffre regional introuvable dans le fichier source.",
        }
    ecart = somme - total_region
    return {
        "indicator": indicateur, "type": "somme",
        "sum_of_provinces": somme,
        "region_value_published": total_region,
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


def _controle_encadrement(indicateur: str, valeurs: list[float],
                          valeur_region: float | None) -> dict:
    mini, maxi = min(valeurs), max(valeurs)
    if valeur_region is None:
        return {
            "indicator": indicateur, "type": "encadrement",
            "province_min": mini, "province_max": maxi,
            "region_value_published": None,
            "status": "warn",
            "comment": "Chiffre regional introuvable dans le fichier source.",
        }
    encadre = mini - 1e-9 <= valeur_region <= maxi + 1e-9
    return {
        "indicator": indicateur, "type": "encadrement",
        "province_min": mini, "province_max": maxi,
        "region_value_published": valeur_region,
        "status": "pass" if encadre else "warn",
        "comment": (
            "La valeur regionale est bien comprise entre le minimum et le "
            "maximum provincial, comme doit l'etre une moyenne ponderee."
            if encadre
            else "La valeur regionale sort de l'intervalle provincial. "
                 "Incoherent pour un taux : a verifier a la main."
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
    coherence = controle_coherence(territoires)
    checks = executer_checks(territoires, couverture, doublons, types, domaines)

    avertissements = []
    for cle, info in couverture["by_indicator"].items():
        if info["remplis"] == 0:
            avertissements.append(
                f"{cle} : aucune valeur. Colonne entierement vide dans les livrables."
            )
    for ctrl in coherence:
        if ctrl["status"] not in ("pass", "skipped"):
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
        "consistency_checks": coherence,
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
        "display_guidance": guidance_affichage(territoires, couverture),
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
    print("  Coherence avec le chiffre regional :")
    for a in coherence:
        if a["type"] == "aucun":
            detail = "pas de chiffre regional dans la source"
        elif a["type"] == "somme":
            detail = f"somme={a['sum_of_provinces']} region={a['region_value_published']}"
        else:
            detail = (f"provinces {a['province_min']}–{a['province_max']} "
                      f"region={a['region_value_published']}")
        print(f"    [{a['status'].upper():4s}] {a['indicator']:22s} {detail}")
    print("-" * 72)
    print(f"  ecrit : {chemin.relative_to(config.ROOT)}")

    return 0 if all(c["status"] == "pass" for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
