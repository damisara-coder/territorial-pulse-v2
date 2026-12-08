"""Test de bout en bout de l'etape VIIRS, sur un raster synthetique compresse.

Usage :
    python -m data_pipeline.tests.test_viirs

Le composite reel exige un compte et pese plusieurs centaines de Mo : on ne
peut donc pas s'en servir pour verifier que la chaine fonctionne. On fabrique
un raster dont on connait la valeur de chaque pixel, on le compresse comme le
fait EOG, et on verifie que le script le decompresse, le valide et sort les
bonnes valeurs.

SECURITE DES DONNEES : tout se passe dans un dossier temporaire. ``RAW_DIR``
est detourne le temps du test puis remis en place. Aucun fichier fabrique ne
peut atteindre data/raw/ ni data/processed/ (regles 1 et 7).
"""

from __future__ import annotations

import csv
import gzip
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

from .. import config

PAS = config.VIIRS_PAS_ATTENDU


def fabriquer_composite(chemin: Path, bbox, valeur_ouest=5.0, valeur_est=25.0) -> None:
    """Raster couvrant bbox, avec un degrade d'ouest en est.

    Le degrade garantit que les provinces n'ont pas toutes la meme moyenne,
    ce qui permet de verifier que le decoupage par polygone fait son travail.
    """
    import tifffile

    ouest, sud, est, nord = bbox
    marge = 0.5
    lon0, lat0 = ouest - marge, nord + marge
    largeur = int((est - ouest + 2 * marge) / PAS)
    hauteur = int((nord - sud + 2 * marge) / PAS)

    rampe = np.linspace(valeur_ouest, valeur_est, largeur, dtype="float32")
    valeurs = np.tile(rampe, (hauteur, 1))

    extratags = [
        (33550, "d", 3, (PAS, PAS, 0.0)),
        (33922, "d", 6, (0, 0, 0, lon0, lat0, 0.0)),
    ]
    tifffile.imwrite(
        str(chemin), valeurs, tile=(256, 256), compression="deflate", extratags=extratags
    )


def main() -> int:
    from .. import geo
    from ..scripts import extract_viirs

    print("=" * 72)
    print("TEST — chaine VIIRS de bout en bout (raster synthetique)")
    print("=" * 72)

    possible, raison = geo.fenetre_disponible()
    if not possible:
        print(f"  SAUTE  {raison}")
        print("-" * 72)
        print("Test saute : la voie raster locale ne peut pas tourner ici.")
        return 0

    limites_reelles = sorted(
        config.RAW_DIR.glob(f"{config.BOUNDARIES_SOURCE_ID}__*.geojson")
    )
    if not limites_reelles:
        print("  Limites administratives absentes, test saute.")
        print("  Lancer d'abord : python -m data_pipeline.scripts.extract_boundaries")
        return 0

    raw_origine = config.RAW_DIR
    with tempfile.TemporaryDirectory() as tmp:
        faux_raw = Path(tmp)
        shutil.copy(limites_reelles[-1], faux_raw / limites_reelles[-1].name)

        geometries, _ = geo.charger_limites(faux_raw / limites_reelles[-1].name)
        bbox = geo.enveloppe(geometries, marge=config.VIIRS_BBOX_MARGIN_DEG)

        brut = faux_raw / "VIIRS-EOG-V22__composite-2023__2026-11-30.tif"
        fabriquer_composite(brut, bbox)
        taille_tif = brut.stat().st_size

        # On compresse comme le fait EOG, et on retire le .tif : le script
        # doit savoir se debrouiller a partir du seul .gz.
        compresse = brut.with_suffix(".tif.gz")
        with brut.open("rb") as src, gzip.open(compresse, "wb") as dst:
            shutil.copyfileobj(src, dst)
        brut.unlink()
        print(f"  Raster synthetique : {taille_tif/1e6:.1f} Mo, "
              f"compresse a {compresse.stat().st_size/1e6:.1f} Mo")
        print()

        # Detournement de RAW_DIR, le temps du test uniquement.
        config.RAW_DIR = faux_raw
        try:
            code = extract_viirs.main([])
        finally:
            config.RAW_DIR = raw_origine

        assert code == 0, f"le script a echoue (code {code})"

        sorties = list(faux_raw.glob("VIIRS-EOG-V22__radiance-zonale__*.csv"))
        assert sorties, "aucun CSV produit"
        lignes = list(csv.DictReader(sorties[0].open(encoding="utf-8", newline="")))

        provinces = [l for l in lignes if l["libelle_province"]]
        region = [l for l in lignes if not l["libelle_province"]]
        assert len(provinces) == len(config.TERRITORIES), (
            f"{len(provinces)} provinces au lieu de {len(config.TERRITORIES)}"
        )
        assert len(region) == 1, "ligne regionale absente"

        vals = [float(l[config.VALUE_LABEL]) for l in provinces]
        val_region = float(region[0][config.VALUE_LABEL])

        print()
        print(f"  Provinces calculees : {len(provinces)}/8")
        print(f"  Etendue provinciale : {min(vals):.3f} a {max(vals):.3f}")
        print(f"  Valeur regionale    : {val_region:.3f}")

        assert all(5.0 <= v <= 25.0 for v in vals), (
            f"valeurs hors du degre impose : {vals}"
        )
        assert min(vals) <= val_region <= max(vals), (
            "la valeur regionale sort de l'intervalle provincial"
        )
        assert max(vals) - min(vals) > 1.0, (
            "toutes les provinces ont presque la meme valeur : le decoupage "
            "par polygone ne fonctionne probablement pas"
        )

        print("  OK  decompression, validation, decoupage et ecriture")
        print("  OK  la valeur regionale est encadree par les provinces")

    print("-" * 72)
    print("Test de bout en bout : succes. Aucun fichier laisse hors du temporaire.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
