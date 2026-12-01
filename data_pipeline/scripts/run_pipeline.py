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
    """Agregation VIIRS. Facultative : elle depend d'un raster et de
    bibliotheques geospatiales qui peuvent ne pas etre installees."""
    # L'import des bibliotheques geospatiales est tardif, a l'interieur du
    # script : le try doit donc englober l'appel, pas seulement l'import du
    # module.
    try:
        from . import extract_viirs
        extract_viirs.main()
    except ImportError as exc:
        print(">>> VIIRS saute : bibliotheque geospatiale absente "
              f"({getattr(exc, 'name', exc)}).")
        print("    Pour l'installer : pip install -r data_pipeline/requirements.txt")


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
