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


def main() -> int:
    parseur = argparse.ArgumentParser(description="Pipeline Territorial Pulse")
    parseur.add_argument(
        "--sans-reseau",
        action="store_true",
        help="ne pas telecharger, reutiliser data/raw/",
    )
    args = parseur.parse_args()

    if args.sans_reseau:
        print(">>> Extraction sautee (--sans-reseau)\n")
    else:
        code = extract_rgph.main()
        if code != 0:
            print("\n/!\\ L'extraction a signale des echecs. "
                  "La transformation continue avec ce qui est disponible.\n")
        print()

    transform.main()
    print()
    return quality_report.main()


if __name__ == "__main__":
    sys.exit(main())
