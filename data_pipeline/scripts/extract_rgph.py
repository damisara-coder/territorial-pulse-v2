"""Etape d'extraction : recupere les donnees du portail RGPH 2024.

Usage :
    python -m data_pipeline.scripts.extract_rgph

Methode
-------
Le pipeline interroge ``/api/v1/chart/data``, l'endpoint que le tableau de bord
public appelle lui-meme. La requete ne contient **que des noms de colonnes et
des filtres d'egalite** — aucune expression SQL.

Pour chaque source, le filtre retient :

* la region du perimetre MVP ;
* le niveau provincial et regional uniquement (``commune IS NULL``) ;
* le seul indicateur dont on a besoin.

Resultat : quelques dizaines de lignes au lieu de 10 000, et surtout un export
**reellement filtre** et reproductible. Voir ``config.RGPH_ROW_LIMIT`` pour le
detail des approches essayees et ecartees.
"""

from __future__ import annotations

import json
import sys

from .. import config
from ..fetcher import AuthenticationRequired, PoliteFetcher


def construire_requete(extraction: dict) -> dict:
    """Prepare les colonnes et les filtres d'une extraction."""
    cols = extraction["columns"]

    # Ordre des colonnes dans le CSV produit. La valeur arrive en dernier,
    # ajoutee par la metrique.
    colonnes = [cols["region"], cols["province"], *cols.get("extra", []), cols["indicator"]]

    filtres = [
        {"col": cols["region"], "op": "IN", "val": [config.REGION_LABEL_HCP]},
        # On exclut le niveau communal : il represente plus de 99 % des lignes
        # et ne sert pas au MVP.
        {"col": cols["commune"], "op": "IS NULL"},
        {"col": cols["indicator"], "op": "IN", "val": list(extraction["indicator_values"])},
        *extraction.get("filters", []),
    ]
    return {"colonnes": colonnes, "filtres": filtres}


def extract_one(fetcher: PoliteFetcher, extraction: dict) -> dict:
    source_id = extraction["source_id"]
    cols = extraction["columns"]
    requete = construire_requete(extraction)

    print(f"  -> {source_id} (jeu de donnees {extraction['dataset_id']})")
    contenu = fetcher.post_chart_data(
        config.RGPH_BASE,
        dataset_id=extraction["dataset_id"],
        columns=requete["colonnes"],
        value_column=cols["value"],
        value_label=config.VALUE_LABEL,
        filters=requete["filtres"],
        row_limit=config.RGPH_ROW_LIMIT,
    )

    texte = contenu.decode("utf-8", errors="replace")
    nb_lignes = max(texte.count("\n") - 1, 0)  # hors en-tete

    if nb_lignes == 0:
        raise RuntimeError(
            f"{source_id} : aucune ligne renvoyee. Un libelle a peut-etre change "
            f"cote HCP (region attendue : {config.REGION_LABEL_HCP!r}, "
            f"indicateur : {extraction['indicator_values']!r})."
        )
    if nb_lignes >= config.RGPH_ROW_LIMIT:
        print(f"    [ALERTE] {nb_lignes} lignes : la limite demandee est atteinte, "
              "le resultat est peut-etre tronque.")

    # On attend la region plus les 8 provinces. Moins = lacune a expliquer.
    attendu = len(config.TERRITORIES) + 1
    if nb_lignes < attendu:
        print(f"    [ALERTE] {nb_lignes} lignes pour {attendu} zones attendues "
              "(region + 8 provinces).")
    else:
        print(f"    [OK] {nb_lignes} lignes")

    fiche = fetcher.deposit_raw(
        contenu,
        source_id=source_id,
        description=extraction["description"],
        extension="csv",
        url=f"{config.RGPH_BASE}/api/v1/chart/data",
        params={
            "dataset_id": extraction["dataset_id"],
            "colonnes": requete["colonnes"],
            "filtres": requete["filtres"],
            "row_limit": config.RGPH_ROW_LIMIT,
            "methode": "POST /api/v1/chart/data (endpoint du tableau de bord public)",
        },
    )
    fiche["lignes"] = nb_lignes
    return fiche


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — portail des resultats du RGPH 2024")
    print(f"Region : {config.REGION_LABEL_HCP}")
    print(f"Niveau : regional et provincial (communes exclues)")
    print(f"Delai minimum entre requetes : {config.HTTP_MIN_DELAY_SECONDS}s")
    print("=" * 72)

    fetcher = PoliteFetcher()
    fiches, echecs = [], []

    for extraction in config.RGPH_EXTRACTIONS:
        try:
            fiches.append(extract_one(fetcher, extraction))
        except AuthenticationRequired as exc:
            print(f"    [BLOQUE] {exc}")
            echecs.append({"source_id": extraction["source_id"], "raison": str(exc)})
        except Exception as exc:  # noqa: BLE001
            print(f"    [ECHEC] {exc}")
            echecs.append({"source_id": extraction["source_id"], "raison": str(exc)})

    journal = config.RAW_DIR / "_journal_telechargements.json"
    journal.write_text(
        json.dumps({"telechargements": fiches, "echecs": echecs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("-" * 72)
    print(f"Fichiers deposes : {len(fiches)}  |  echecs : {len(echecs)}")
    print(f"Journal : {journal.relative_to(config.ROOT)}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
