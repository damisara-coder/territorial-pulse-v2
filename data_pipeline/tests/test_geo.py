"""Tests de l'agregation zonale, sur un raster synthetique.

Usage :
    python -m data_pipeline.tests.test_geo

Pourquoi un raster synthetique
------------------------------
Le composite VIIRS reel pese plusieurs gigaoctets et exige un compte. On ne
peut donc pas s'en servir pour verifier que le code est juste. On fabrique
donc un petit raster dont on connait la valeur de chaque pixel par
construction : si la moyenne zonale calculee ne tombe pas exactement sur la
valeur attendue, c'est le code qui est faux.

Ces fichiers sont ecrits dans un dossier temporaire et detruits ensuite. Ils
ne touchent jamais data/raw/ ni data/processed/ : aucune valeur fabriquee ne
doit pouvoir se retrouver dans un livrable (regles 1 et 7).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
from shapely.geometry import box

from .. import config
from ..geo import enveloppe, lire_fenetre, moyenne_zonale

PAS = 1 / 240  # 15 secondes d'arc, comme VIIRS
LON0, LAT0 = -180.0, 75.0  # coin superieur gauche, comme VIIRS


def fabriquer_raster(chemin: Path, valeurs: np.ndarray) -> None:
    import tifffile

    extratags = [
        (33550, "d", 3, (PAS, PAS, 0.0)),
        (33922, "d", 6, (0, 0, 0, LON0, LAT0, 0.0)),
    ]
    tifffile.imwrite(
        str(chemin), valeurs.astype("float32"), tile=(256, 256),
        compression="deflate", extratags=extratags,
    )


def lon_de(col: int) -> float:
    return LON0 + (col + 0.5) * PAS


def lat_de(lig: int) -> float:
    return LAT0 - (lig + 0.5) * PAS


def test_lecture_fenetre(dossier: Path) -> None:
    """La fenetre lue doit contenir exactement les pixels demandes."""
    h = w = 900
    # Valeur unique par pixel : on saura d'ou vient chaque chiffre.
    valeurs = (np.arange(h)[:, None] * 10000 + np.arange(w)[None, :]).astype("float32")
    chemin = dossier / "grille.tif"
    fabriquer_raster(chemin, valeurs)

    bbox = (lon_de(100), lat_de(200), lon_de(150), lat_de(120))
    fenetre = lire_fenetre(chemin, bbox)

    assert fenetre.valeurs.shape[0] > 0, "fenetre vide"
    attendu = valeurs[120, 100]
    trouve = fenetre.valeurs[
        int(np.argmin(np.abs(fenetre.lats - lat_de(120)))),
        int(np.argmin(np.abs(fenetre.lons - lon_de(100)))),
    ]
    assert trouve == attendu, f"pixel (120,100) : {trouve} au lieu de {attendu}"
    print(f"  OK  lecture de fenetre : pixel (120,100) = {trouve:.0f}")


def test_moyenne_constante(dossier: Path) -> None:
    """Sur un raster constant, la moyenne zonale vaut cette constante."""
    h = w = 600
    valeurs = np.full((h, w), 7.5, dtype="float32")
    chemin = dossier / "constant.tif"
    fabriquer_raster(chemin, valeurs)

    zone = box(lon_de(100), lat_de(200), lon_de(200), lat_de(100))
    fenetre = lire_fenetre(chemin, zone.bounds)
    stats = moyenne_zonale(fenetre, zone)

    assert stats["pixels"] > 1000, f"trop peu de pixels : {stats['pixels']}"
    assert abs(stats["moyenne"] - 7.5) < 1e-6, f"moyenne = {stats['moyenne']}"
    print(f"  OK  moyenne constante : {stats['moyenne']:.4f} sur {stats['pixels']} pixels")


def test_moyenne_connue(dossier: Path) -> None:
    """Deux moities de valeurs differentes : la moyenne doit etre exacte."""
    h = w = 600
    valeurs = np.zeros((h, w), dtype="float32")
    valeurs[:, :300] = 10.0
    valeurs[:, 300:] = 20.0
    chemin = dossier / "deux_moities.tif"
    fabriquer_raster(chemin, valeurs)

    # Zone couvrant 100 colonnes a gauche (10.0) et 100 a droite (20.0).
    zone = box(lon_de(200), lat_de(400), lon_de(400), lat_de(200))
    fenetre = lire_fenetre(chemin, zone.bounds)
    stats = moyenne_zonale(fenetre, zone)

    assert abs(stats["moyenne"] - 15.0) < 0.2, f"moyenne = {stats['moyenne']}, attendu ~15"
    print(f"  OK  moyenne de deux moities : {stats['moyenne']:.4f} (attendu ~15)")


def test_nodata_exclu(dossier: Path) -> None:
    """Les pixels nodata ne doivent pas entrer dans la moyenne."""
    h = w = 400
    valeurs = np.full((h, w), 5.0, dtype="float32")
    valeurs[:, :200] = config.VIIRS_NODATA
    chemin = dossier / "nodata.tif"
    fabriquer_raster(chemin, valeurs)

    zone = box(lon_de(50), lat_de(300), lon_de(350), lat_de(50))
    fenetre = lire_fenetre(chemin, zone.bounds)

    sans = moyenne_zonale(fenetre, zone, nodata=config.VIIRS_NODATA)
    avec = moyenne_zonale(fenetre, zone, nodata=None)

    assert abs(sans["moyenne"] - 5.0) < 1e-6, f"nodata non exclu : {sans['moyenne']}"
    assert avec["moyenne"] < 0, "le test lui-meme est mal construit"
    assert sans["pixels"] < sans["pixels_dans_zone"], "le comptage ne distingue pas nodata"
    print(f"  OK  nodata exclu : {sans['moyenne']:.4f} contre {avec['moyenne']:.1f} sans exclusion")


def test_limites_reelles() -> None:
    """Les limites administratives reelles, si elles sont deja telechargees."""
    from ..geo import charger_limites

    candidats = sorted(config.RAW_DIR.glob(f"{config.BOUNDARIES_SOURCE_ID}__*.geojson"))
    if not candidats:
        print("  --  limites administratives absentes, test saute")
        return

    geometries, avertissements = charger_limites(candidats[-1])
    assert not avertissements, f"avertissements inattendus : {avertissements}"
    assert len(geometries) == len(config.TERRITORIES), (
        f"{len(geometries)} geometries pour {len(config.TERRITORIES)} territoires"
    )
    ouest, sud, est, nord = enveloppe(geometries)
    # Le nord du Maroc : environ 34-36 N, 6-4 W.
    assert -7 < ouest < -4, f"longitude ouest inattendue : {ouest}"
    assert 33 < sud < 36, f"latitude sud inattendue : {sud}"
    assert 34 < nord < 37, f"latitude nord inattendue : {nord}"
    print(f"  OK  8 limites reelles chargees, enveloppe "
          f"({ouest:.2f}, {sud:.2f}) -> ({est:.2f}, {nord:.2f})")


def main() -> int:
    from ..geo import fenetre_disponible

    print("=" * 72)
    print("TESTS — agregation zonale")
    print("=" * 72)

    possible, raison = fenetre_disponible()
    if not possible:
        # On ne fait pas echouer une suite pour une protection systeme qu'on
        # ne doit pas contourner. On le dit clairement et on saute.
        print(f"  SAUTE  {raison}")
        print("-" * 72)
        print("Tests sautes : la voie raster locale ne peut pas tourner ici.")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        dossier = Path(tmp)
        test_lecture_fenetre(dossier)
        test_moyenne_constante(dossier)
        test_moyenne_connue(dossier)
        test_nodata_exclu(dossier)
    test_limites_reelles()
    print("-" * 72)
    print("Tous les tests passent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
