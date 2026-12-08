"""Orchestrateur : lance les trois etapes du pipeline dans l'ordre.

Usage :
    python -m data_pipeline.scripts.run_pipeline
    python -m data_pipeline.scripts.run_pipeline --sans-reseau

L'option ``--sans-reseau`` saute l'extraction et retravaille les fichiers deja
presents dans ``data/raw/``. Utile pour rejouer la transformation sans
solliciter le serveur du HCP (regle 4).

Code de sortie : 0 si tous les controles qualite passent, 1 sinon.
"""

from __future__ import annotations

import argparse
import sys

from . import extract_rgph, quality_report, transform


def etape_viirs() -> None:
    """Radiance nocturne, via l'export Earth Engine.

    La voie retenue depuis que l'Earth Observation Group a ferme le
    telechargement direct aux non-abonnes (1er juin 2026) : le calcul zonal
    se fait chez eux, on ne reprend qu'un CSV de huit lignes.

    Le script `extract_viirs` reste dans le depot pour l'autre voie, celle
    qui part d'un composite GeoTIFF local : il est teste et fonctionnel, mais
    il suppose d'avoir obtenu le fichier par un autre moyen.
    """
    from . import extract_viirs_gee
    extract_viirs_gee.main()


def main() -> int:
    parseur = argparse.ArgumentParser(description="Pipeline Territorial Pulse")
    parseur.add_argument(
        "--sans-reseau",
        action="store_true",
        help="ne pas telecharger, reutiliser data/raw/",
    )
    args = parseur.parse_args()

    if args.sans_reseau:
        print(">>> Extractions reseau sautees (--sans-reseau)\n")
    else:
        code = extract_rgph.main()
        if code != 0:
            print("\n/!\\ L'extraction a signale des echecs. "
                  "La suite continue avec ce qui est disponible.\n")
        print()

        from . import extract_boundaries, extract_tourism
        extract_boundaries.main()
        print()
        extract_tourism.main()
        print()

        from . import extract_exposure
        extract_exposure.main()
        print()

    # VIIRS tourne meme en --sans-reseau : si le raster est deja depose,
    # l'agregation est purement locale.
    etape_viirs()
    print()

    transform.main()
    print()
    return quality_report.main()


if __name__ == "__main__":
    sys.exit(main())
