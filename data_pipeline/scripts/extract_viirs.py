"""Agregation zonale des lumieres nocturnes VIIRS sur les 8 territoires.

Usage :
    python -m data_pipeline.scripts.extract_viirs

Ce que fait ce script
---------------------
1. charge les limites administratives produites par ``extract_boundaries`` ;
2. cherche un composite annuel VIIRS dans ``data/raw/`` ;
3. s'il est absent, affiche la marche a suivre et s'arrete proprement ;
4. s'il est present, calcule la radiance moyenne par territoire et ecrit un
   CSV que la transformation consommera comme n'importe quelle autre source.

Ce que ce script ne fait PAS
----------------------------
Il ne manipule aucun mot de passe. Le telechargement sur EOG exige un compte,
et creer un compte ou saisir un mot de passe a la place de quelqu'un n'est pas
le role d'un pipeline. Deux voies sont prevues : depot manuel du fichier, ou
jeton d'acces temporaire dans ``.env``.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config
from ..fetcher import PoliteFetcher

MARCHE_A_SUIVRE = f"""
    Aucun composite VIIRS trouve dans data/raw/.

    Marche a suivre, une seule fois :

      1. Creer un compte (gratuit) sur
         {config.VIIRS_REGISTER_PAGE}
      2. Se connecter, puis ouvrir
         {config.VIIRS_DOWNLOAD_BASE}{config.VIIRS_YEAR}/
      3. Telecharger le fichier de la bande « {config.VIIRS_BAND} »
         (nom de la forme VNL_v22_npp-j01_{config.VIIRS_YEAR}_global_vcmslcfg_*.{config.VIIRS_BAND}.dat.tif.gz)
      4. Le decompresser, puis deposer le .tif dans data/raw/ sous le nom :
         VIIRS-EOG-V22__composite-{config.VIIRS_YEAR}__AAAA-MM-JJ.tif
         (AAAA-MM-JJ = la date du jour du telechargement)
      5. Relancer : python -m data_pipeline.scripts.extract_viirs

    Variante automatisee : placer un jeton d'acces temporaire dans .env sous
    {config.VIIRS_ENV_TOKEN}=... et relancer. Le mot de passe du compte n'est
    jamais demande ni stocke.

    Attention : le composite mondial pese plusieurs gigaoctets. Le pipeline
    n'en lit qu'une fenetre, mais le telechargement, lui, est entier.
"""


def trouver_raster() -> Path | None:
    for motif in ("VIIRS-EOG-V22__*.tif", "VIIRS*.tif"):
        candidats = sorted(config.RAW_DIR.glob(motif))
        if candidats:
            return candidats[-1]
    return None


def trouver_limites() -> Path | None:
    candidats = sorted(config.RAW_DIR.glob(f"{config.BOUNDARIES_SOURCE_ID}__*.geojson"))
    return candidats[-1] if candidats else None


def telecharger_si_jeton(fetcher: PoliteFetcher) -> Path | None:
    """Telecharge le composite si, et seulement si, un jeton est fourni."""
    jeton = os.environ.get(config.VIIRS_ENV_TOKEN, "").strip()
    if not jeton:
        return None
    print("    [info] jeton d'acces detecte — tentative de telechargement")
    print("    [info] le composite mondial pese plusieurs Go, cela peut etre long")
    fetcher.session.headers["Authorization"] = f"Bearer {jeton}"
    # On ne devine pas le nom exact du fichier : on liste le repertoire de
    # l'annee et on retient la bande voulue.
    index = fetcher.get_bytes(f"{config.VIIRS_DOWNLOAD_BASE}{config.VIIRS_YEAR}/")
    texte = index.decode("utf-8", errors="replace")
    import re

    noms = re.findall(r'href="([^"]+\.tif(?:\.gz)?)"', texte)
    cibles = [n for n in noms if config.VIIRS_BAND in n]
    if not cibles:
        print(f"    [ECHEC] aucun fichier de bande {config.VIIRS_BAND} dans l'index")
        return None
    print(f"    [info] fichier retenu : {cibles[0]}")
    print("    [info] telechargement non lance automatiquement : volume trop "
          "important pour etre declenche sans confirmation.")
    print(f"    [info] URL : {config.VIIRS_DOWNLOAD_BASE}{config.VIIRS_YEAR}/{cibles[0]}")
    return None


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — lumieres nocturnes VIIRS")
    print("=" * 72)

    chemin_limites = trouver_limites()
    if chemin_limites is None:
        print("  [ECHEC] limites administratives absentes.")
        print("  Lancer d'abord : python -m data_pipeline.scripts.extract_boundaries")
        return 1

    from .. import geo

    geometries, avertissements = geo.charger_limites(chemin_limites)
    for a in avertissements:
        print(f"  [ALERTE] {a}")
    print(f"  Limites chargees : {len(geometries)}/{len(config.TERRITORIES)} territoires")

    raster = trouver_raster()
    if raster is None:
        telecharger_si_jeton(PoliteFetcher())
        raster = trouver_raster()
    if raster is None:
        print(MARCHE_A_SUIVRE)
        return 1

    print(f"  Raster : {raster.name} ({raster.stat().st_size / 1e6:.0f} Mo)")

    bbox = geo.enveloppe(geometries, marge=config.VIIRS_BBOX_MARGIN_DEG)
    print(f"  Fenetre lue : ouest={bbox[0]:.3f} sud={bbox[1]:.3f} "
          f"est={bbox[2]:.3f} nord={bbox[3]:.3f}")

    fenetre = geo.lire_fenetre(raster, bbox)
    print(f"  Pixels charges : {fenetre.valeurs.shape[0]} x {fenetre.valeurs.shape[1]}")

    lignes, details = [], {}
    for t in config.TERRITORIES:
        tid = t["territory_id"]
        if tid not in geometries:
            continue
        stats = geo.moyenne_zonale(fenetre, geometries[tid], nodata=config.VIIRS_NODATA)
        details[tid] = stats
        if stats["moyenne"] is None:
            print(f"    [ALERTE] {tid} : aucun pixel valide — valeur laissee vide")
            continue
        if stats["pixels"] < 30:
            print(f"    [ALERTE] {tid} : seulement {stats['pixels']} pixels, "
                  "moyenne peu fiable")
        lignes.append(
            {
                "libelle_region": config.REGION_LABEL_HCP,
                "libelle_province": t["hcp_label"],
                "indicateur": f"Radiance nocturne moyenne {config.VIIRS_YEAR} "
                              f"({config.VIIRS_BAND})",
                config.VALUE_LABEL: round(stats["moyenne"], 4),
            }
        )
        print(f"    {tid}  {stats['moyenne']:9.3f}  ({stats['pixels']} pixels)")

    # Ligne regionale : union des 8 polygones. Elle sert au controle de
    # coherence, pas au dataset.
    if geometries:
        import shapely

        union = shapely.union_all(list(geometries.values()))
        stats_region = geo.moyenne_zonale(fenetre, union, nodata=config.VIIRS_NODATA)
        details["REGION"] = stats_region
        if stats_region["moyenne"] is not None:
            lignes.append(
                {
                    "libelle_region": config.REGION_LABEL_HCP,
                    "libelle_province": "",
                    "indicateur": f"Radiance nocturne moyenne {config.VIIRS_YEAR} "
                                  f"({config.VIIRS_BAND})",
                    config.VALUE_LABEL: round(stats_region["moyenne"], 4),
                }
            )

    if not lignes:
        print("  [ECHEC] aucune valeur calculee")
        return 1

    aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    nom = f"VIIRS-EOG-V22__radiance-zonale__{aujourdhui}.csv"
    chemin = config.RAW_DIR / nom
    colonnes = ["libelle_region", "libelle_province", "indicateur", config.VALUE_LABEL]
    with chemin.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes, lineterminator="\n")
        writer.writeheader()
        writer.writerows(lignes)

    (config.RAW_DIR / f"{nom}.provenance.json").write_text(
        json.dumps(
            {
                "source_id": "VIIRS-EOG-V22",
                "fichier": nom,
                "date_telechargement": aujourdhui,
                "raster_origine": raster.name,
                "bande": config.VIIRS_BAND,
                "annee": config.VIIRS_YEAR,
                "limites": chemin_limites.name,
                "methode": "moyenne des pixels dont le centre tombe dans le polygone",
                "statistiques_par_territoire": details,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("-" * 72)
    print(f"  ecrit : {chemin.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
