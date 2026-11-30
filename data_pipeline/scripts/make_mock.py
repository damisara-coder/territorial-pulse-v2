"""Genere les donnees FICTIVES de data/mock/ (regle 7).

Usage :
    python -m data_pipeline.scripts.make_mock

But : permettre au backend et au frontend de developper contre le contrat de
donnees avant que les donnees reelles soient completes. Les fichiers produits
respectent le contrat a 100 %, mais **toutes les valeurs sont inventees**.

Trois garde-fous pour qu'on ne puisse jamais les confondre avec du reel :

1. ``metadata.is_mock`` vaut ``true`` ;
2. ``metadata.warning`` porte un avertissement explicite ;
3. chaque entree de ``sources`` vaut ``"MOCK"`` et jamais un source_id reel.

Le generateur est a graine fixe : deux executions donnent le meme resultat,
donc aucun diff parasite dans Git.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from datetime import datetime, timezone

from .. import config

AVERTISSEMENT = "DONNEES FICTIVES — NE PAS PUBLIER NI PRESENTER COMME UN RESULTAT"
GRAINE = 20261130


def main() -> int:
    print("=" * 72)
    print("GENERATION DES DONNEES FICTIVES — data/mock/")
    print("=" * 72)

    alea = random.Random(GRAINE)
    config.MOCK_DIR.mkdir(parents=True, exist_ok=True)

    territoires = []
    for t in config.TERRITORIES:
        population = alea.randrange(80_000, 1_500_000, 1_000)
        indicateurs = {
            "unemployment_rate": round(alea.uniform(6.0, 24.0), 1),
            "population": population,
            "establishment_count": int(population * alea.uniform(0.015, 0.045)),
            "tourism_activity": alea.randrange(20_000, 2_000_000, 1_000),
            "night_lights": round(alea.uniform(0.5, 45.0), 2),
        }
        # Un trou volontaire, pour que le frontend soit oblige de gerer le cas
        # d'une valeur absente des le depart plutot que de le decouvrir tard.
        if t["territory_id"] == "TNG-04":
            indicateurs["tourism_activity"] = None

        territoires.append(
            {
                "territory_id": t["territory_id"],
                "region": config.REGION_DISPLAY,
                "territory_name": t["territory_name"],
                "admin_code": None,
                "year": config.REFERENCE_YEAR,
                "indicators": indicateurs,
                "sources": {
                    k: (None if indicateurs[k] is None else "MOCK")
                    for k in config.INDICATOR_KEYS
                },
                "indicator_years": {
                    k: (None if indicateurs[k] is None else config.REFERENCE_YEAR)
                    for k in config.INDICATOR_KEYS
                },
            }
        )

    document = {
        "metadata": {
            "dataset_version": f"{config.DATASET_VERSION}-mock",
            "contract_version": config.CONTRACT_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "region_scope": [config.REGION_DISPLAY],
            "reference_year": config.REFERENCE_YEAR,
            "territory_count": len(territoires),
            "indicator_keys": list(config.INDICATOR_KEYS),
            "is_mock": True,
            "warning": AVERTISSEMENT,
        },
        "territories": territoires,
    }

    chemin_json = config.MOCK_DIR / "territorial_data.json"
    chemin_json.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    colonnes = (
        ["territory_id", "region", "territory_name", "admin_code", "year"]
        + list(config.INDICATOR_KEYS)
        + [f"src_{k}" for k in config.INDICATOR_KEYS]
        + [f"yr_{k}" for k in config.INDICATOR_KEYS]
    )
    chemin_csv = config.MOCK_DIR / "territorial_data.csv"
    with chemin_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes, lineterminator="\n")
        writer.writeheader()
        for t in territoires:
            ligne = {
                "territory_id": t["territory_id"],
                "region": t["region"],
                "territory_name": t["territory_name"],
                "admin_code": "",
                "year": t["year"],
            }
            for k in config.INDICATOR_KEYS:
                v = t["indicators"][k]
                ligne[k] = "" if v is None else v
                ligne[f"src_{k}"] = t["sources"][k] or ""
                ligne[f"yr_{k}"] = t["indicator_years"][k] or ""
            writer.writerow(ligne)

    print(f"  ecrit : {chemin_json.relative_to(config.ROOT)}")
    print(f"  ecrit : {chemin_csv.relative_to(config.ROOT)}")
    print(f"  {AVERTISSEMENT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
