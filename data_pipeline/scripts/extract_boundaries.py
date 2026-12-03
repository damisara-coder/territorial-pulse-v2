"""Recupere les limites administratives des 8 territoires du perimetre.

Usage :
    python -m data_pipeline.scripts.extract_boundaries

Source : geoBoundaries (gbOpen), niveau ADM2 du Maroc. Ouvert, sans compte,
sous licence CC BY 4.0. Verifie le 2026-11-30.

Ces polygones ne servent qu'a une chose : decouper le raster VIIRS par
territoire. Ils ne produisent aucun indicateur par eux-memes.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from .. import config
from ..fetcher import PoliteFetcher


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — limites administratives (geoBoundaries ADM2)")
    print("=" * 72)

    fetcher = PoliteFetcher()

    print("  -> fiche du jeu de donnees")
    fiche = json.loads(fetcher.get_bytes(config.GEOBOUNDARIES_API).decode("utf-8"))
    if isinstance(fiche, list):
        fiche = fiche[0]

    url = fiche.get("gjDownloadURL")
    if not url:
        print("    [ECHEC] la fiche ne contient pas d'URL de telechargement")
        return 1

    licence = fiche.get("boundaryLicense") or fiche.get("licenseDetail") or "non precisee"
    print(f"    licence  : {licence}")
    print(f"    source   : {fiche.get('boundarySource')} — {fiche.get('boundarySourceURL')}")
    print(f"    millesime: {fiche.get('boundaryYearRepresented')} "
          f"(mise a jour amont : {fiche.get('sourceDataUpdateDate')})")

    print("  -> geometries ADM2")
    contenu = fetcher.get_bytes(url)
    donnees = json.loads(contenu.decode("utf-8"))
    entites = donnees.get("features", [])
    print(f"    {len(entites)} entites ADM2 au Maroc")

    # On ne garde que les 8 territoires du perimetre.
    index: dict[str, list[dict]] = {}
    for f in entites:
        nom = f.get("properties", {}).get("shapeName", "")
        index.setdefault(config.cle_administrative(nom), []).append(f)

    retenues, absents = [], []
    for t in config.TERRITORIES:
        cle = config.normalize(t["hcp_label"])
        candidats = index.get(cle, [])
        if not candidats:
            absents.append(t)
            continue
        f = dict(candidats[0])
        # On inscrit notre identifiant stable dans les proprietes, pour que le
        # fichier filtre se suffise a lui-meme.
        f["properties"] = {
            **f.get("properties", {}),
            "territory_id": t["territory_id"],
            "territory_name": t["territory_name"],
        }
        retenues.append(f)
        print(f"    OK  {t['territory_id']}  <- {candidats[0]['properties']['shapeName'].strip()}")

    for t in absents:
        print(f"    ABSENT  {t['territory_id']} ({t['territory_name']})")

    if absents:
        print(f"    [ALERTE] {len(absents)} territoire(s) sans limite administrative. "
              "L'agregation VIIRS sera incomplete et la lacune sera documentee.")

    filtre = {
        "type": "FeatureCollection",
        "metadata": {
            "source_id": config.BOUNDARIES_SOURCE_ID,
            "licence": licence,
            "licence_source": fiche.get("licenseSource"),
            "millesime": fiche.get("boundaryYearRepresented"),
            "source_amont": fiche.get("boundarySource"),
            "source_amont_url": fiche.get("boundarySourceURL"),
            "maj_amont": fiche.get("sourceDataUpdateDate"),
            "avertissement": (
                "Limites derivees d'OpenStreetMap (millesime 2017). Elles peuvent "
                "differer a la marge des limites officielles du HCP (2024). "
                "Elles ne servent qu'au decoupage du raster VIIRS."
            ),
            "url_telechargement": url,
            "date_telechargement": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "territoires": len(retenues),
        },
        "features": retenues,
    }

    fetcher.deposit_raw(
        json.dumps(filtre, ensure_ascii=False).encode("utf-8"),
        source_id=config.BOUNDARIES_SOURCE_ID,
        description="limites-provinces",
        extension="geojson",
        url=url,
        params={"niveau": "ADM2", "pays": "MAR", "filtre": "8 territoires du perimetre"},
    )

    print("-" * 72)
    print(f"Territoires avec limites : {len(retenues)}/{len(config.TERRITORIES)}")
    return 1 if absents else 0


if __name__ == "__main__":
    sys.exit(main())
