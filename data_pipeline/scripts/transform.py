"""Etape de transformation : des fichiers bruts vers le contrat de donnees.

Usage :
    python -m data_pipeline.scripts.transform

Produit :
    data/processed/territorial_data.json
    data/processed/territorial_data.csv
    data/processed/sources_catalog.json

Principes appliques
-------------------
* **Regle 1** — aucune valeur inventee. Une donnee introuvable reste ``None``
  en JSON et vide en CSV. Jamais 0, jamais "N/A".
* **Regle 2** — toute valeur non nulle porte un ``source_id`` et une annee.
* **Le rapprochement des noms** passe par :func:`config.normalize`, jamais par
  egalite de chaines : le HCP ecrit "Al Hoceima", nous ecrivons "Al Hoceïma".
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config

NIVEAU_PROVINCE = 1  # nombre de " -> " dans la colonne Zone


# ---------------------------------------------------------------------------
# Lecture des fichiers bruts
# ---------------------------------------------------------------------------


def dernier_fichier(source_id: str) -> Path | None:
    """Le fichier brut le plus recent pour une source donnee."""
    candidats = sorted(config.RAW_DIR.glob(f"{source_id}__*.csv"))
    return candidats[-1] if candidats else None


def lire_csv(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def province_depuis_zone(zone: str) -> str | None:
    """Extrait le nom de province d'une Zone hierarchique.

    "Tanger-Tetouan-Al Hoceima -> Tetouan" -> "Tetouan"
    Renvoie None si la ligne n'est pas au niveau provincial.
    """
    if zone.count("->") != NIVEAU_PROVINCE:
        return None
    return zone.split("->")[1].strip()


def valeur_numerique(brut: str | None) -> float | None:
    if brut is None:
        return None
    brut = brut.strip().replace(" ", "").replace(" ", "")
    if not brut:
        return None
    try:
        return float(brut)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Extracteurs par indicateur
# ---------------------------------------------------------------------------


def extraire_population() -> tuple[dict[str, float], list[str]]:
    """population : RGPH 2024, population municipale, Ensemble / Ensemble."""
    avertissements: list[str] = []
    chemin = dernier_fichier("HCP-RGPH-2024-POP")
    if chemin is None:
        avertissements.append("HCP-RGPH-2024-POP : aucun fichier brut trouve")
        return {}, avertissements

    valeurs: dict[str, float] = {}
    for ligne in lire_csv(chemin):
        if ligne.get("Milieu") != "Ensemble" or ligne.get("Sexe") != "Ensemble":
            continue
        if ligne.get("Titre de l'indicateur") != config.POPULATION_INDICATOR_LABEL:
            continue
        province = province_depuis_zone(ligne.get("Zone", ""))
        if province is None:
            continue
        territory_id = config.HCP_LABEL_TO_ID.get(config.normalize(province))
        if territory_id is None:
            continue  # province hors de notre perimetre
        val = valeur_numerique(ligne.get("Valeurs de l'indicateur"))
        if val is not None:
            valeurs[territory_id] = val
    return valeurs, avertissements


def extraire_chomage() -> tuple[dict[str, float], list[str]]:
    """unemployment_rate : RGPH 2024, taux de chomage, Ensemble / Ensemble."""
    avertissements: list[str] = []
    chemin = dernier_fichier("HCP-RGPH-2024-ACT")
    if chemin is None:
        avertissements.append("HCP-RGPH-2024-ACT : aucun fichier brut trouve")
        return {}, avertissements

    valeurs: dict[str, float] = {}
    for ligne in lire_csv(chemin):
        if ligne.get("Milieu") != "Ensemble" or ligne.get("Sexe") != "Ensemble":
            continue
        if ligne.get("Titre de l'indicateur") != config.UNEMPLOYMENT_INDICATOR_LABEL:
            continue
        province = province_depuis_zone(ligne.get("Zone", ""))
        if province is None:
            continue
        territory_id = config.HCP_LABEL_TO_ID.get(config.normalize(province))
        if territory_id is None:
            continue
        val = valeur_numerique(ligne.get("Valeur de l'indicateur"))
        if val is not None:
            valeurs[territory_id] = val

    if not valeurs:
        avertissements.append(
            "HCP-RGPH-2024-ACT : aucune province de la region dans l'export. "
            "L'export du portail est plafonne a 10 000 lignes, saturees par le "
            "niveau communal. Un export filtre par region est necessaire "
            "(voir docs/data_sources.md)."
        )
    return valeurs, avertissements


def extraire_etablissements() -> tuple[dict[str, float], list[str]]:
    """establishment_count : CEE 2024, etablissements a but lucratif."""
    avertissements: list[str] = []
    chemin = dernier_fichier("HCP-CEE-2024")
    if chemin is None:
        avertissements.append("HCP-CEE-2024 : aucun fichier brut trouve")
        return {}, avertissements

    cible = config.normalize(config.ESTABLISHMENT_TYPE_LABEL)
    valeurs: dict[str, float] = {}
    for ligne in lire_csv(chemin):
        type_etab = (ligne.get("Type d'établissement") or "").strip()
        if config.normalize(type_etab) != cible:
            continue
        province = province_depuis_zone(ligne.get("Zone", ""))
        if province is None:
            continue
        territory_id = config.HCP_LABEL_TO_ID.get(config.normalize(province))
        if territory_id is None:
            continue
        val = valeur_numerique(ligne.get("Nombre des établissements"))
        if val is not None:
            valeurs[territory_id] = val
    return valeurs, avertissements


# ---------------------------------------------------------------------------
# Assemblage
# ---------------------------------------------------------------------------

EXTRACTEURS = {
    "population": (extraire_population, "HCP-RGPH-2024-POP", 2024),
    "unemployment_rate": (extraire_chomage, "HCP-RGPH-2024-ACT", 2024),
    "establishment_count": (extraire_etablissements, "HCP-CEE-2024", 2024),
    # Non integres a ce stade — voir docs/data_sources.md
    "tourism_activity": (None, "OBS-TOUR-TBN", None),
    "night_lights": (None, "VIIRS-EOG-V22", None),
}


def construire_territoires() -> tuple[list[dict], list[str]]:
    collecte: dict[str, dict[str, float]] = {}
    avertissements: list[str] = []

    for cle, (fonction, _source_id, _annee) in EXTRACTEURS.items():
        if fonction is None:
            collecte[cle] = {}
            continue
        valeurs, avs = fonction()
        collecte[cle] = valeurs
        avertissements.extend(avs)
        print(f"  {cle:22s} : {len(valeurs)}/{len(config.TERRITORIES)} territoires")

    territoires = []
    for t in config.TERRITORIES:
        tid = t["territory_id"]
        indicateurs: dict[str, float | int | None] = {}
        sources: dict[str, str | None] = {}
        annees: dict[str, int | None] = {}

        for cle in config.INDICATOR_KEYS:
            _f, source_id, annee = EXTRACTEURS[cle]
            val = collecte.get(cle, {}).get(tid)
            if val is None:
                # Regle 1 : absence explicite, jamais une valeur de remplacement.
                indicateurs[cle] = None
                sources[cle] = None
                annees[cle] = None
            else:
                if config.INDICATOR_TYPES[cle] == "int":
                    indicateurs[cle] = int(round(val))
                else:
                    indicateurs[cle] = round(float(val), 4)
                sources[cle] = source_id
                annees[cle] = annee

        territoires.append(
            {
                "territory_id": tid,
                "region": config.REGION_DISPLAY,
                "territory_name": t["territory_name"],
                "admin_code": None,
                "year": config.REFERENCE_YEAR,
                "indicators": indicateurs,
                "sources": sources,
                "indicator_years": annees,
            }
        )

    return territoires, avertissements


def ecrire_json(territoires: list[dict]) -> Path:
    document = {
        "metadata": {
            "dataset_version": config.DATASET_VERSION,
            "contract_version": config.CONTRACT_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "region_scope": [config.REGION_DISPLAY],
            "reference_year": config.REFERENCE_YEAR,
            "territory_count": len(territoires),
            "indicator_keys": list(config.INDICATOR_KEYS),
            "is_mock": False,
        },
        "territories": territoires,
    }
    chemin = config.PROCESSED_DIR / "territorial_data.json"
    chemin.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return chemin


def ecrire_csv(territoires: list[dict]) -> Path:
    colonnes = (
        ["territory_id", "region", "territory_name", "admin_code", "year"]
        + list(config.INDICATOR_KEYS)
        + [f"src_{k}" for k in config.INDICATOR_KEYS]
        + [f"yr_{k}" for k in config.INDICATOR_KEYS]
    )
    chemin = config.PROCESSED_DIR / "territorial_data.csv"
    with chemin.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes, lineterminator="\n")
        writer.writeheader()
        for t in sorted(territoires, key=lambda x: (x["territory_id"], x["year"])):
            ligne = {
                "territory_id": t["territory_id"],
                "region": t["region"],
                "territory_name": t["territory_name"],
                "admin_code": "" if t["admin_code"] is None else t["admin_code"],
                "year": t["year"],
            }
            for k in config.INDICATOR_KEYS:
                v = t["indicators"][k]
                ligne[k] = "" if v is None else v
                ligne[f"src_{k}"] = t["sources"][k] or ""
                ligne[f"yr_{k}"] = t["indicator_years"][k] or ""
            writer.writerow(ligne)
    return chemin


def ecrire_catalogue() -> Path:
    """Catalogue de provenance : resout source_id -> URL, periode, fichier."""
    catalogue = {}
    for source_id, meta in config.SOURCES_CATALOG.items():
        entree = dict(meta)
        fichier = dernier_fichier(source_id)
        provenance = None
        if fichier is not None:
            fiche = fichier.with_suffix(fichier.suffix + ".provenance.json")
            if fiche.exists():
                provenance = json.loads(fiche.read_text(encoding="utf-8"))
        entree["fichier_origine"] = (
            str(fichier.relative_to(config.ROOT)).replace("\\", "/") if fichier else None
        )
        entree["provenance"] = provenance
        catalogue[source_id] = entree

    chemin = config.PROCESSED_DIR / "sources_catalog.json"
    chemin.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "sources": catalogue,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return chemin


def main() -> int:
    print("=" * 72)
    print("TRANSFORMATION — vers le contrat de donnees")
    print("=" * 72)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    territoires, avertissements = construire_territoires()

    chemins = [ecrire_json(territoires), ecrire_csv(territoires), ecrire_catalogue()]
    print("-" * 72)
    for c in chemins:
        print(f"  ecrit : {c.relative_to(config.ROOT)}")

    if avertissements:
        print("-" * 72)
        print("AVERTISSEMENTS :")
        for a in avertissements:
            print(f"  - {a}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
