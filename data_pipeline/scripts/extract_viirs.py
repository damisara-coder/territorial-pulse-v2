"""Agregation zonale des lumieres nocturnes VIIRS sur les 8 territoires.

Usage :
    python -m data_pipeline.scripts.extract_viirs
    python -m data_pipeline.scripts.extract_viirs --verifier

Ce que fait ce script
---------------------
1. charge les limites administratives produites par ``extract_boundaries`` ;
2. cherche un composite annuel VIIRS dans ``data/raw/`` (``.tif`` ou ``.tif.gz``) ;
3. s'il est absent, affiche la marche a suivre et s'arrete proprement ;
4. s'il est present, le **valide** avant tout calcul, puis calcule la radiance
   moyenne par territoire et ecrit un CSV que la transformation consommera
   comme n'importe quelle autre source.

Pourquoi une validation separee
-------------------------------
Le composite mondial se telecharge en une fois et pese lourd. Si le fichier
recupere n'est pas le bon — mauvaise bande, mauvaise projection, archive non
decompressee — mieux vaut le dire en trois secondes avec un message precis
que d'echouer au milieu d'un calcul, ou pire, de produire un chiffre faux.

``--verifier`` ne fait que cette validation, sans rien calculer.

Ce que ce script ne fait PAS
----------------------------
Il ne manipule aucun mot de passe. Creer un compte ou saisir un mot de passe
a la place de quelqu'un n'est pas le role d'un pipeline.
"""

from __future__ import annotations

import csv
import gzip
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config

MARCHE_A_SUIVRE = f"""
    Aucun composite VIIRS trouve dans data/raw/.

    Marche a suivre, une seule fois :

      1. Ouvrir le listing de l'annee :
         {config.VIIRS_DOWNLOAD_BASE}{config.VIIRS_YEAR}/

         L'acces est protege : vous serez redirigee vers une page
         "Sign in to your account".

      2. Creer un compte (gratuit) : cliquer "New user? Register" sous le
         formulaire, puis se connecter. L'inscription n'a pas d'adresse
         fixe, elle passe par ce lien.
         /!\\ https://eogdata.mines.edu/register/ renvoie 404, bien que
         leur page produit y renvoie.

      3. Dans la liste, reperer le fichier dont le nom contient a la fois
         l'annee {config.VIIRS_YEAR} et la bande "average" + "masked".
         Selon les millesimes, EOG ecrit cette bande "average_masked" ou
         "average-masked" : leur propre page utilise les deux orthographes.
         Prendre l'extension .tif ou .tif.gz, peu importe.

         /!\\ NE PAS prendre "average" tout court : cette bande-la conserve le
         fond, ce qui melange bruit de capteur et activite reelle.
         Les autres bandes (cf_cvg, cvg, max, median, min) ne nous servent pas.

      4. Deposer le fichier tel quel dans data/raw/ sous le nom :
         VIIRS-EOG-V22__composite-{config.VIIRS_YEAR}__AAAA-MM-JJ.tif
         ou .tif.gz s'il est compresse — le script decompresse tout seul.
         AAAA-MM-JJ = la date du jour du telechargement.

      5. Verifier avant de calculer :
         python -m data_pipeline.scripts.extract_viirs --verifier

    Taille attendue : EOG ne publie aucune taille. Par le calcul, la grille
    mondiale fait environ 86 400 x 33 600 pixels, soit ~2,9 milliards de
    valeurs. Le GeoTIFF etant compresse en interne, le fichier reste bien
    en dessous de cet ordre de grandeur, mais prevoir plusieurs centaines de
    Mo a quelques Go, et autant d'espace disque libre pour la decompression.

    Variante sans telechargement manuel : placer un jeton d'acces temporaire
    dans .env sous {config.VIIRS_ENV_TOKEN}=... Le mot de passe du compte
    n'est jamais demande ni stocke.
"""


# ---------------------------------------------------------------------------
# Recherche et preparation du fichier
# ---------------------------------------------------------------------------


def chemin_affiche(chemin: Path) -> str:
    """Chemin relatif au projet quand c'est possible, absolu sinon.

    Les tests detournent RAW_DIR vers un dossier temporaire, qui n'est pas
    sous la racine du projet : relative_to() y leverait une exception.
    """
    try:
        return str(chemin.relative_to(config.ROOT))
    except ValueError:
        return str(chemin)


def trouver_raster() -> Path | None:
    """Cherche un composite, compresse ou non, le plus recent d'abord."""
    candidats: list[Path] = []
    for motif in ("VIIRS*.tif", "VIIRS*.tif.gz", "*.tif", "*.tif.gz"):
        candidats.extend(config.RAW_DIR.glob(motif))
    # On ecarte nos propres sorties CSV et les fichiers de limites.
    candidats = [c for c in candidats if "radiance-zonale" not in c.name]
    if not candidats:
        return None
    # Un .tif deja decompresse est prefere a son .gz.
    candidats.sort(key=lambda p: (p.suffix == ".gz", p.name))
    return candidats[0]


def decompresser_si_besoin(chemin: Path) -> Path:
    """Decompresse un .gz une seule fois, a cote du fichier d'origine."""
    if chemin.suffix != ".gz":
        return chemin
    cible = chemin.with_suffix("")  # retire .gz
    if cible.exists():
        print(f"    [cache] deja decompresse : {cible.name}")
        return cible
    print(f"    [decompression] {chemin.name} -> {cible.name}")
    print("    (une seule fois ; cela peut prendre plusieurs minutes)")
    with gzip.open(chemin, "rb") as source, cible.open("wb") as sortie:
        shutil.copyfileobj(source, sortie, length=16 * 1024 * 1024)
    print(f"    [ok] {cible.stat().st_size / 1e6:.0f} Mo decompresses")
    return cible


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def valider(chemin: Path, bbox: tuple[float, float, float, float]) -> list[str]:
    """Verifie qu'un fichier est bien le composite attendu.

    Renvoie la liste des problemes. Vide = fichier exploitable.
    """
    import tifffile

    problemes: list[str] = []

    nom = chemin.name.lower()
    if not any(m in nom for m in config.VIIRS_BAND_MOTIFS) and "composite" not in nom:
        problemes.append(
            f"Le nom {chemin.name!r} ne mentionne ni la bande attendue ni "
            "'composite'. Verifier qu'il s'agit bien de la bande average/masked."
        )

    try:
        # Les valeurs de tags doivent etre lues TANT QUE le fichier est ouvert :
        # tifffile les charge paresseusement et avertit si on y touche apres.
        with tifffile.TiffFile(str(chemin)) as tf:
            page = tf.pages[0]
            largeur, hauteur = page.imagewidth, page.imagelength
            dtype = page.dtype
            tuile = (page.tilewidth, page.tilelength) if page.is_tiled else None
            a_geo = 33550 in page.tags and 33922 in page.tags
            echelle = tuple(page.tags[33550].value) if a_geo else None
            calage = tuple(page.tags[33922].value) if a_geo else None
    except Exception as exc:  # noqa: BLE001
        return [f"Fichier illisible comme TIFF : {type(exc).__name__}: {exc}"]

    print(f"    dimensions : {largeur} x {hauteur} pixels, type {dtype}")
    print(f"    tuilage    : {tuile if tuile else 'non tuile (bandes)'}")

    if not a_geo:
        problemes.append(
            "Tags de georeferencement absents (33550 ModelPixelScale et/ou "
            "33922 ModelTiepoint). Ce n'est pas un GeoTIFF geographique."
        )
        return problemes

    pas_x, pas_y = echelle[0], echelle[1]
    lon0, lat0 = calage[3], calage[4]
    print(f"    resolution : {pas_x:.8f} deg/pixel (attendu {config.VIIRS_PAS_ATTENDU:.8f})")
    print(f"    coin haut-gauche : ({lon0}, {lat0})")

    if abs(pas_x - config.VIIRS_PAS_ATTENDU) > 1e-6:
        problemes.append(
            f"Resolution {pas_x:.8f} deg/pixel au lieu de "
            f"{config.VIIRS_PAS_ATTENDU:.8f} (15 secondes d'arc). "
            "Mauvais produit, ou raster reprojete."
        )

    # Le raster couvre-t-il vraiment notre perimetre ?
    ouest_r = lon0
    est_r = lon0 + largeur * pas_x
    nord_r = lat0
    sud_r = lat0 - hauteur * pas_y
    ouest, sud, est, nord = bbox
    if not (ouest_r <= ouest and est_r >= est and sud_r <= sud and nord_r >= nord):
        problemes.append(
            f"Le raster couvre ({ouest_r:.2f},{sud_r:.2f})->({est_r:.2f},{nord_r:.2f}) "
            f"et ne contient pas le perimetre ({ouest:.2f},{sud:.2f})->({est:.2f},{nord:.2f})."
        )
    else:
        print(f"    couverture : OK, le perimetre est inclus")

    if not tuile:
        problemes.append(
            "Le fichier n'est pas tuile : la lecture par fenetre devra decoder "
            "des bandes entieres, ce qui sera lent et gourmand en memoire. "
            "Le calcul reste possible."
        )

    return problemes


# ---------------------------------------------------------------------------


def preparer() -> tuple[Path, dict, object] | None:
    """Limites + raster valide, ou None si quelque chose manque."""
    from .. import geo

    candidats = sorted(config.RAW_DIR.glob(f"{config.BOUNDARIES_SOURCE_ID}__*.geojson"))
    if not candidats:
        print("  [ECHEC] limites administratives absentes.")
        print("  Lancer d'abord : python -m data_pipeline.scripts.extract_boundaries")
        return None
    chemin_limites = candidats[-1]

    geometries, avertissements = geo.charger_limites(chemin_limites)
    for a in avertissements:
        print(f"  [ALERTE] {a}")
    print(f"  Limites chargees : {len(geometries)}/{len(config.TERRITORIES)} territoires")
    if not geometries:
        return None

    raster = trouver_raster()
    if raster is None:
        jeton = os.environ.get(config.VIIRS_ENV_TOKEN, "").strip()
        if jeton:
            print("    [info] un jeton d'acces est present, mais le telechargement "
                  "automatique n'est pas declenche : le volume est trop important "
                  "pour partir sans confirmation.")
            print(f"    [info] listing a ouvrir : "
                  f"{config.VIIRS_DOWNLOAD_BASE}{config.VIIRS_YEAR}/")
        print(MARCHE_A_SUIVRE)
        return None

    print(f"  Fichier trouve : {raster.name} ({raster.stat().st_size / 1e6:.0f} Mo)")
    raster = decompresser_si_besoin(raster)

    bbox = geo.enveloppe(geometries, marge=config.VIIRS_BBOX_MARGIN_DEG)
    print("  Validation du raster :")
    problemes = valider(raster, bbox)
    if problemes:
        print()
        for p in problemes:
            print(f"  [PROBLEME] {p}")
        print()
        print("  Aucun calcul n'est lance sur un fichier douteux : une valeur")
        print("  fausse serait pire qu'une valeur absente (regle 1).")
        return None

    return raster, geometries, bbox


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    verif_seule = "--verifier" in argv

    print("=" * 72)
    print("VERIFICATION" if verif_seule else "EXTRACTION", "— lumieres nocturnes VIIRS")
    print("=" * 72)

    prepare = preparer()
    if prepare is None:
        return 1
    raster, geometries, bbox = prepare

    if verif_seule:
        print("-" * 72)
        print("  Fichier valide. Lancer sans --verifier pour calculer.")
        return 0

    from .. import geo

    print(f"  Fenetre lue : ouest={bbox[0]:.3f} sud={bbox[1]:.3f} "
          f"est={bbox[2]:.3f} nord={bbox[3]:.3f}")
    fenetre = geo.lire_fenetre(raster, bbox)
    print(f"  Pixels charges : {fenetre.valeurs.shape[0]} x {fenetre.valeurs.shape[1]}")

    libelle = (f"Radiance nocturne moyenne {config.VIIRS_YEAR} "
               f"(bande {config.VIIRS_BAND})")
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
        lignes.append({
            "libelle_region": config.REGION_LABEL_HCP,
            "libelle_province": t["hcp_label"],
            "indicateur": libelle,
            config.VALUE_LABEL: round(stats["moyenne"], 4),
        })
        print(f"    {tid}  {stats['moyenne']:9.3f}  ({stats['pixels']} pixels)")

    import shapely

    union = shapely.union_all(list(geometries.values()))
    stats_region = geo.moyenne_zonale(fenetre, union, nodata=config.VIIRS_NODATA)
    details["REGION"] = stats_region
    if stats_region["moyenne"] is not None:
        lignes.append({
            "libelle_region": config.REGION_LABEL_HCP,
            "libelle_province": "",
            "indicateur": libelle,
            config.VALUE_LABEL: round(stats_region["moyenne"], 4),
        })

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
                "date_calcul": aujourdhui,
                "raster_origine": raster.name,
                "bande": config.VIIRS_BAND,
                "annee": config.VIIRS_YEAR,
                "methode": "moyenne des pixels dont le centre tombe dans le polygone",
                "nodata_exclu": config.VIIRS_NODATA,
                "statistiques_par_territoire": details,
            },
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8",
    )

    print("-" * 72)
    print(f"  ecrit : {chemin_affiche(chemin)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
