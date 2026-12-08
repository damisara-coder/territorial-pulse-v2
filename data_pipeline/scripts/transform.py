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

L'extraction est **generique** : elle est pilotee par ``config.RGPH_EXTRACTIONS``
et ne connait aucune specificite de source. Ajouter un indicateur issu du meme
portail ne demande donc pas une ligne de code ici.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config

# Indicateurs dont aucune source n'est encore branchee.
# Vide depuis que le tourisme est alimente par data.gov.ma : les cinq
# indicateurs ont desormais une source declaree, meme quand sa couverture
# est partielle.
NON_INTEGRES: dict[str, str] = {}


def toutes_les_extractions() -> list[dict]:
    """Sources du portail RGPH, puis sources alimentees par un fichier local."""
    return [*config.RGPH_EXTRACTIONS, *config.LOCAL_EXTRACTIONS]


# ---------------------------------------------------------------------------
# Lecture des fichiers bruts
# ---------------------------------------------------------------------------


def dernier_fichier(source_id: str, motif: str | None = None) -> Path | None:
    """Le fichier brut le plus recent pour une source donnee.

    ``motif`` permet de designer explicitement un fichier quand plusieurs
    portent le meme ``source_id`` — par exemple l'export brut d'Earth Engine
    et notre version normalisee. Compter sur l'ordre alphabetique dans ce cas
    serait un piege silencieux.
    """
    candidats = sorted(config.RAW_DIR.glob(motif or f"{source_id}__*.csv"))
    return candidats[-1] if candidats else None


def lire_csv(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def annee_du_fichier(extraction: dict) -> int | None:
    """Millesime lu DANS le fichier, quand la source le porte elle-meme.

    Certaines sources ne sont pas rattachees a une annee fixe : une saisie
    manuelle vaut pour l'annee du document saisi, qui peut changer d'une
    campagne a l'autre. La colonne voyage donc avec les valeurs, plutot que
    d'etre figee dans la configuration.
    """
    colonne = extraction.get("year_column")
    if not colonne:
        return None
    chemin = dernier_fichier(extraction["source_id"], extraction.get("file_glob"))
    if chemin is None:
        return None
    for ligne in lire_csv(chemin):
        brut = (ligne.get(colonne) or "").strip()
        if brut.isdigit():
            return int(brut)
    return None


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
# Extraction generique
# ---------------------------------------------------------------------------


def extraire(extraction: dict) -> tuple[dict[str, float], list[str]]:
    """Lit un fichier brut et renvoie {territory_id: valeur}.

    Ne retient que les lignes de niveau provincial : celles dont la colonne
    province est renseignee. Les lignes regionales (province vide) servent au
    controle d'additivite, pas au dataset.
    """
    avertissements: list[str] = []
    source_id = extraction["source_id"]
    chemin = dernier_fichier(source_id, extraction.get("file_glob"))
    if chemin is None:
        avertissements.append(f"{source_id} : aucun fichier brut trouve")
        return {}, avertissements

    cols = extraction["columns"]
    lignes = lire_csv(chemin)
    if not lignes:
        avertissements.append(f"{source_id} : fichier brut vide")
        return {}, avertissements

    manquantes = [
        c for c in (cols["province"], config.VALUE_LABEL) if c not in lignes[0]
    ]
    if manquantes:
        avertissements.append(
            f"{source_id} : colonnes absentes du fichier brut {manquantes}. "
            "Le format de la source a peut-etre change."
        )
        return {}, avertissements

    valeurs: dict[str, float] = {}
    inconnues: set[str] = set()

    for ligne in lignes:
        province = (ligne.get(cols["province"]) or "").strip()
        if not province:
            continue  # ligne regionale
        territory_id = config.HCP_LABEL_TO_ID.get(config.normalize(province))
        if territory_id is None:
            inconnues.add(province)
            continue
        val = valeur_numerique(ligne.get(config.VALUE_LABEL))
        if val is not None:
            valeurs[territory_id] = val

    if inconnues:
        # Regle 5 : on ne jette rien en silence, meme hors perimetre.
        avertissements.append(
            f"{source_id} : provinces ignorees car hors perimetre MVP : "
            f"{sorted(inconnues)}"
        )

    attendus = {t["territory_id"] for t in config.TERRITORIES}
    absents = attendus - set(valeurs)
    if absents:
        avertissements.append(
            f"{source_id} : aucune valeur pour {sorted(absents)}"
        )

    return valeurs, avertissements


# ---------------------------------------------------------------------------
# Assemblage
# ---------------------------------------------------------------------------


def construire_territoires() -> tuple[list[dict], list[str]]:
    collecte: dict[str, dict[str, float]] = {}
    sources_par_cle: dict[str, str | None] = {}
    annees_par_cle: dict[str, int | None] = {}
    avertissements: list[str] = []

    for extraction in toutes_les_extractions():
        cle = extraction["indicator_key"]

        # Un indicateur peut avoir PLUSIEURS sources declarees, par ordre de
        # preference : la premiere qui porte des valeurs gagne, les suivantes
        # sont des replis. On ne melange jamais deux sources dans une meme
        # colonne — ce serait reunir des millesimes et des perimetres
        # differents sous un seul chiffre.
        if collecte.get(cle):
            print(f"  {cle:22s} : repli {extraction['source_id']} non utilise "
                  f"(source preferee deja renseignee)")
            continue

        valeurs, avs = extraire(extraction)
        collecte[cle] = valeurs
        sources_par_cle[cle] = extraction["source_id"]
        # Chaque source porte son propre millesime : VIIRS n'est pas en 2024.
        # Priorite a l'annee lue dans le fichier quand la source la porte.
        annee = annee_du_fichier(extraction)
        if annee is None:
            annee = extraction.get("year") or config.REFERENCE_YEAR
        annees_par_cle[cle] = annee
        avertissements.extend(avs)
        print(f"  {cle:22s} : {len(valeurs)}/{len(config.TERRITORIES)} territoires"
              f"  [{extraction['source_id']}]")

    for cle, source_id in NON_INTEGRES.items():
        collecte[cle] = {}
        sources_par_cle[cle] = source_id
        annees_par_cle[cle] = None
        print(f"  {cle:22s} : 0/{len(config.TERRITORIES)} territoires (source non integree)")

    territoires = []
    for t in config.TERRITORIES:
        tid = t["territory_id"]
        indicateurs: dict[str, float | int | None] = {}
        sources: dict[str, str | None] = {}
        annees: dict[str, int | None] = {}

        for cle in config.INDICATOR_KEYS:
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
                sources[cle] = sources_par_cle.get(cle)
                annees[cle] = annees_par_cle.get(cle)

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
