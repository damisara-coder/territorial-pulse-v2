"""Limites administratives et agregation zonale, sans GDAL ni rasterio.

Pourquoi sans rasterio
----------------------
Sur la machine de developpement, une **strategie de controle d'application
Windows** (WDAC / AppLocker) refuse de charger les DLL de ``rasterio``. Ce
n'est pas un defaut d'installation et ce n'est pas contournable : c'est une
protection systeme, on ne la desactive pas.

On lit donc le GeoTIFF avec ``tifffile``, qui est du Python pur appuye sur
``numpy`` et ``imagecodecs``, et on construit les masques avec ``shapely``.
Les deux se chargent sans probleme.

Avantage inattendu : ``tifffile.imread(selection=...)`` ne decode que les
tuiles necessaires. Le composite VIIRS mondial pese plusieurs gigaoctets et ne
tiendrait pas en memoire ; on n'en lit qu'une fenetre de quelques milliers de
pixels autour du perimetre.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape

from . import config


# ---------------------------------------------------------------------------
# Limites administratives
# ---------------------------------------------------------------------------


def charger_limites(chemin: Path) -> tuple[dict[str, object], list[str]]:
    """Lit un GeoJSON et renvoie {territory_id: geometrie}.

    Le rapprochement passe par :func:`config.cle_administrative`, jamais par
    egalite de chaines. Toute entite non appariee est signalee, jamais ignoree
    en silence (regle 5).
    """
    avertissements: list[str] = []
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    entites = donnees.get("features", [])

    index: dict[str, list[dict]] = {}
    for f in entites:
        nom = f.get("properties", {}).get("shapeName", "")
        index.setdefault(config.cle_administrative(nom), []).append(f)

    geometries: dict[str, object] = {}
    for t in config.TERRITORIES:
        cle = config.normalize(t["hcp_label"])
        candidats = index.get(cle, [])
        if not candidats:
            avertissements.append(
                f"{t['territory_id']} ({t['territory_name']}) : aucune limite "
                f"administrative trouvee pour la cle {cle!r}"
            )
            continue
        if len(candidats) > 1:
            avertissements.append(
                f"{t['territory_id']} : {len(candidats)} entites portent la meme "
                f"cle {cle!r} — la premiere est retenue, a verifier"
            )
        geometries[t["territory_id"]] = shape(candidats[0]["geometry"])

    return geometries, avertissements


def enveloppe(geometries: dict[str, object], marge: float = 0.0) -> tuple[float, float, float, float]:
    """Boite englobante de toutes les geometries, en degres."""
    boites = [g.bounds for g in geometries.values()]
    ouest = min(b[0] for b in boites) - marge
    sud = min(b[1] for b in boites) - marge
    est = max(b[2] for b in boites) + marge
    nord = max(b[3] for b in boites) + marge
    return ouest, sud, est, nord


# ---------------------------------------------------------------------------
# Lecture d'une fenetre de GeoTIFF
# ---------------------------------------------------------------------------


class LectureFenetreIndisponible(RuntimeError):
    """La lecture par fenetre ne peut pas fonctionner sur cette machine."""


def fenetre_disponible() -> tuple[bool, str]:
    """Dit si la lecture par fenetre d'un GeoTIFF est possible ici.

    ``tifffile.imread(selection=...)`` ne decode que les tuiles voulues, mais
    il s'appuie pour cela sur ``zarr`` et ``numcodecs``. Sur la machine de
    developpement, la meme strategie de controle d'application Windows qui
    bloque ``rasterio`` bloque desormais une DLL de ``numcodecs``.

    Ce n'est pas contournable et ce n'est pas un defaut d'installation : une
    protection systeme ne se desactive pas pour faire passer un pipeline.
    On le detecte et on le dit, plutot que de planter au milieu d'un calcul.

    La voie Earth Engine n'est pas concernee : elle ne lit qu'un CSV.
    """
    try:
        import numcodecs  # noqa: F401
        import zarr  # noqa: F401
    except ImportError as exc:
        return False, (
            f"lecture par fenetre indisponible ({getattr(exc, 'name', exc)} "
            "ne se charge pas). Sur Windows, une strategie de controle "
            "d'application peut bloquer ses DLL. La voie Earth Engine "
            "(extract_viirs_gee) n'est pas concernee."
        )
    return True, ""


class FenetreRaster:
    """Un morceau de raster, avec les coordonnees de chaque pixel."""

    def __init__(self, valeurs: np.ndarray, lons: np.ndarray, lats: np.ndarray):
        self.valeurs = valeurs
        self.lons = lons
        self.lats = lats


def lire_fenetre(chemin: Path, bbox: tuple[float, float, float, float]) -> FenetreRaster:
    """Lit uniquement la zone du raster couvrant ``bbox`` (ouest, sud, est, nord).

    Suppose un GeoTIFF en coordonnees geographiques (WGS84) avec les tags
    standard ModelPixelScale (33550) et ModelTiepoint (33922), ce qui est le
    cas des composites VIIRS.
    """
    import tifffile

    possible, raison = fenetre_disponible()
    if not possible:
        raise LectureFenetreIndisponible(raison)

    ouest, sud, est, nord = bbox

    with tifffile.TiffFile(str(chemin)) as tf:
        page = tf.pages[0]
        if 33550 not in page.tags or 33922 not in page.tags:
            raise ValueError(
                f"{chemin.name} : tags de georeferencement absents (33550 / 33922). "
                "Le fichier n'est pas un GeoTIFF geographique standard."
            )
        pas_x, pas_y = page.tags[33550].value[0], page.tags[33550].value[1]
        calage = page.tags[33922].value
        # Coin superieur gauche du pixel (0, 0)
        lon0, lat0 = calage[3], calage[4]
        hauteur, largeur = page.imagelength, page.imagewidth

    # Indices de colonnes et de lignes encadrant la boite demandee.
    col_min = max(int(np.floor((ouest - lon0) / pas_x)), 0)
    col_max = min(int(np.ceil((est - lon0) / pas_x)) + 1, largeur)
    lig_min = max(int(np.floor((lat0 - nord) / pas_y)), 0)
    lig_max = min(int(np.ceil((lat0 - sud) / pas_y)) + 1, hauteur)

    if col_min >= col_max or lig_min >= lig_max:
        raise ValueError(
            "La boite englobante ne recoupe pas le raster. "
            f"Raster : {largeur}x{hauteur} a partir de ({lon0}, {lat0})."
        )

    bloc = tifffile.imread(
        str(chemin), selection=(slice(lig_min, lig_max), slice(col_min, col_max))
    )
    bloc = np.asarray(bloc, dtype="float64")

    # Coordonnees du CENTRE de chaque pixel.
    lons = lon0 + (np.arange(col_min, col_max) + 0.5) * pas_x
    lats = lat0 - (np.arange(lig_min, lig_max) + 0.5) * pas_y
    return FenetreRaster(bloc, lons, lats)


# ---------------------------------------------------------------------------
# Agregation zonale
# ---------------------------------------------------------------------------


def moyenne_zonale(fenetre: FenetreRaster, geometrie, nodata: float | None = None) -> dict:
    """Moyenne des pixels dont le CENTRE tombe dans la geometrie.

    Methode volontairement simple et explicite : un pixel compte entierement
    ou pas du tout, selon la position de son centre. C'est la convention la
    plus courante, et la seule qu'on puisse expliquer en une phrase dans un
    rapport.

    Renvoie aussi le nombre de pixels retenus : une moyenne calculee sur trop
    peu de pixels n'est pas fiable, et le controle qualite doit pouvoir le
    signaler.
    """
    grille_lon, grille_lat = np.meshgrid(fenetre.lons, fenetre.lats)
    dedans = shapely.contains_xy(geometrie, grille_lon, grille_lat)

    valeurs = fenetre.valeurs
    valide = dedans & np.isfinite(valeurs)
    if nodata is not None:
        valide &= valeurs != nodata

    retenues = valeurs[valide]
    if retenues.size == 0:
        return {"moyenne": None, "pixels": 0, "pixels_dans_zone": int(dedans.sum())}

    return {
        "moyenne": float(np.mean(retenues)),
        "mediane": float(np.median(retenues)),
        "min": float(np.min(retenues)),
        "max": float(np.max(retenues)),
        "pixels": int(retenues.size),
        "pixels_dans_zone": int(dedans.sum()),
    }
