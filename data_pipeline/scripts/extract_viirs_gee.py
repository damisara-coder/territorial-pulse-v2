"""Reprend l'export Earth Engine et le met au format du pipeline.

Usage :
    python -m data_pipeline.scripts.extract_viirs_gee

Pourquoi passer par Earth Engine
--------------------------------
Depuis le 1er juin 2026, l'Earth Observation Group reserve le telechargement
de ses composites VIIRS aux abonnes payants. Google Earth Engine heberge le
meme produit (NOAA/VIIRS/DNB/ANNUAL_V22) et fait le calcul zonal cote
serveur : il n'y a plus de fichier de plusieurs centaines de Mo a rapatrier,
seulement un CSV de huit lignes.

Ce que ce script attend
-----------------------
Le CSV exporte par ``data_pipeline/earthengine/viirs_zonal.js``, depose dans
``data/raw/`` sous le nom ``VIIRS-GEE-V22__radiance-zonale__AAAA-MM-JJ.csv``.
Earth Engine y ecrit au moins les colonnes ``territory_id``, ``mean`` et
``count``.

Il n'y a aucun rapprochement de noms a faire : les polygones envoyes a Earth
Engine portaient deja nos identifiants, et ils reviennent tels quels. C'est
tout l'interet d'avoir inline les limites dans le script plutot que de passer
par un jeu de polygones tiers.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config

# En dessous de ce nombre de pixels, une moyenne zonale n'est pas fiable.
PIXELS_MINIMUM = 30

MARCHE_A_SUIVRE = """
    Aucun export Earth Engine trouve dans data/raw/.

    Marche a suivre, une seule fois :

      1. Creer un compte Earth Engine (gratuit pour la recherche et
         l'enseignement) : https://code.earthengine.google.com
         Un projet Google Cloud est demande a l'inscription.

      2. Ouvrir le fichier data_pipeline/earthengine/viirs_zonal.js,
         copier son contenu ENTIER et le coller dans l'editeur, puis "Run".
         Les 8 polygones sont deja dans le script : rien a televerser.

      3. Onglet "Tasks", a droite : lancer la tache d'export.
         Le CSV arrive dans ton Google Drive.

      4. Deposer ce CSV dans data/raw/ sous le nom :
         VIIRS-GEE-V22__radiance-zonale__AAAA-MM-JJ.csv
         (AAAA-MM-JJ = la date du jour)

      5. Relancer cette commande.
"""


def trouver_export() -> Path | None:
    candidats = sorted(config.RAW_DIR.glob("VIIRS-GEE-V22__radiance-zonale__*.csv"))
    # On ecarte nos propres sorties normalisees d'une execution precedente.
    candidats = [c for c in candidats if not c.name.endswith(".normalise.csv")]
    return candidats[-1] if candidats else None


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — radiance nocturne VIIRS via Earth Engine")
    print("=" * 72)

    export = trouver_export()
    if export is None:
        print(MARCHE_A_SUIVRE)
        return 1

    print(f"  Export trouve : {export.name}")
    with export.open(encoding="utf-8-sig", newline="") as fh:
        lignes = list(csv.DictReader(fh))

    if not lignes:
        print("  [ECHEC] export vide")
        return 1

    colonnes = set(lignes[0])
    manquantes = {"territory_id", "mean"} - colonnes
    if manquantes:
        print(f"  [ECHEC] colonnes absentes : {sorted(manquantes)}")
        print(f"  Colonnes trouvees : {sorted(colonnes)}")
        print("  Le script Earth Engine a-t-il bien ete lance tel quel ?")
        return 1

    libelle = (f"Radiance nocturne moyenne {config.VIIRS_YEAR} "
               f"(bande {config.VIIRS_BAND}, Earth Engine)")
    attendus = {t["territory_id"] for t in config.TERRITORIES}
    sorties, details, avertissements = [], {}, []

    print()
    print(f"  {'id':8s} {'territoire':16s} {'radiance':>10s} {'pixels':>8s}")

    for ligne in lignes:
        tid = (ligne.get("territory_id") or "").strip()
        if tid not in attendus:
            avertissements.append(f"identifiant inconnu dans l'export : {tid!r}")
            continue
        brut = (ligne.get("mean") or "").strip()
        if not brut:
            # Regle 1 : pas de valeur de remplacement.
            avertissements.append(f"{tid} : radiance absente, laissee vide")
            continue
        try:
            valeur = float(brut)
        except ValueError:
            avertissements.append(f"{tid} : valeur illisible {brut!r}")
            continue

        pixels = None
        if ligne.get("count"):
            try:
                pixels = int(float(ligne["count"]))
            except ValueError:
                pixels = None
        if pixels is not None and pixels < PIXELS_MINIMUM:
            avertissements.append(
                f"{tid} : seulement {pixels} pixels, moyenne peu fiable"
            )

        territoire = config.TERRITORY_BY_ID[tid]
        details[tid] = {"moyenne": valeur, "pixels": pixels}
        sorties.append({
            "libelle_region": config.REGION_LABEL_HCP,
            "libelle_province": territoire["hcp_label"],
            "indicateur": libelle,
            config.VALUE_LABEL: round(valeur, 4),
        })
        print(f"  {tid:8s} {territoire['territory_name']:16s} "
              f"{valeur:10.3f} {pixels if pixels is not None else '-':>8}")

    absents = sorted(attendus - set(details))
    if absents:
        avertissements.append(f"territoires absents de l'export : {absents}")

    if not sorties:
        print("  [ECHEC] aucune valeur exploitable")
        for a in avertissements:
            print(f"    - {a}")
        return 1

    # Controle de coherence : une radiance moyenne ne se somme pas. On verifie
    # que les valeurs restent dans un domaine plausible pour ce produit.
    hors_domaine = [t for t, d in details.items() if d["moyenne"] < 0]
    if hors_domaine:
        avertissements.append(
            f"radiance negative pour {hors_domaine} : a verifier, le produit "
            "masque est normalement positif ou nul"
        )

    aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    nom = f"VIIRS-GEE-V22__radiance-zonale__{aujourdhui}.normalise.csv"
    chemin = config.RAW_DIR / nom
    colonnes_sortie = ["libelle_region", "libelle_province", "indicateur",
                       config.VALUE_LABEL]
    with chemin.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes_sortie, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorties)

    (config.RAW_DIR / f"{nom}.provenance.json").write_text(
        json.dumps({
            "source_id": "VIIRS-GEE-V22",
            "fichier": nom,
            "export_origine": export.name,
            "plateforme": "Google Earth Engine",
            "jeu": "NOAA/VIIRS/DNB/ANNUAL_V22",
            "bande": config.VIIRS_BAND,
            "annee": config.VIIRS_YEAR,
            "resolution_m": 463.83,
            "date_extraction": aujourdhui,
            "limites": "geoBoundaries ADM2 (ODbL), simplifiees a 0.001 degre",
            "ecart_surface_simplification": "0.037 pour cent",
            "methode": "ee.Reducer.mean() sur le polygone de chaque territoire",
            "statistiques_par_territoire": details,
            "limites_interpretation": [
                "Signal INDIRECT, pas une mesure economique.",
                "Sensible a l'eclairage public, aux zones portuaires, a la "
                "couverture nuageuse et au passage au LED, qui fait baisser la "
                "radiance SANS baisse d'activite.",
                "A lire comme une tendance relative, jamais comme un niveau "
                "absolu ni comme un substitut de PIB local.",
            ],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("-" * 72)
    print(f"  {len(sorties)}/{len(config.TERRITORIES)} territoires")
    print(f"  ecrit : {nom}")
    if avertissements:
        print("  AVERTISSEMENTS :")
        for a in avertissements:
            print(f"    - {a}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
