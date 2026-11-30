"""Etape d'extraction : recupere les exports CSV du portail RGPH 2024.

Usage :
    python -m data_pipeline.scripts.extract_rgph

Pourquoi un filtre et pas un ``row_limit`` plus grand
----------------------------------------------------
Les tableaux du portail sont configures avec ``row_limit = 10000``. Sans
filtre, les ~10 000 lignes renvoyees sont presque toutes communales : les
provinces de Tanger-Tetouan-Al Hoceima tombent hors de la troncature, et
surtout **le contenu de l'export n'est pas garanti stable d'une execution a
l'autre**, ce qui ruine la reproductibilite.

Deux facons de regler ca :

1. relever ``row_limit`` par parametre d'URL — c'est une manipulation de
   parametres destinee a depasser une limite configuree par le site.
   **Ecarte** (regle 3) ;
2. utiliser ``extra_form_data``, le mecanisme de filtrage natif du tableau de
   bord, celui-la meme que declenche le bouton « Appliquer le Filtre ».
   **Retenu.**

Le filtre retient la region et exclut le niveau communal, ce qui ramene
l'export a quelques centaines de lignes — moins de travail pour leur serveur
que la requete non filtree.
"""

from __future__ import annotations

import json
import sys

from .. import config
from ..fetcher import AuthenticationRequired, PoliteFetcher


def build_form_data(extraction: dict) -> str:
    """Construit le ``form_data`` attendu par l'API du portail.

    On n'y met qu'un filtre : la region voulue, et l'exclusion des communes.
    ``row_limit`` n'est volontairement pas touche.
    """
    form_data = {
        "slice_id": extraction["slice_id"],
        "extra_form_data": {
            "filters": [
                {
                    "col": extraction["region_column"],
                    "op": "IN",
                    "val": [config.REGION_LABEL_HCP],
                },
                {
                    "col": extraction["commune_column"],
                    "op": "IS NULL",
                },
            ]
        },
    }
    return json.dumps(form_data, ensure_ascii=False, separators=(",", ":"))


def extract_one(fetcher: PoliteFetcher, extraction: dict) -> dict:
    source_id = extraction["source_id"]
    url = f"{config.RGPH_BASE}/api/v1/chart/{extraction['slice_id']}/data/"
    params = {
        "format": "csv",
        "type": "full",
        "form_data": build_form_data(extraction),
    }

    print(f"  -> {source_id} (tableau {extraction['slice_id']})")
    contenu = fetcher.get_bytes(url, params=params)

    texte = contenu.decode("utf-8", errors="replace")
    nb_lignes = texte.count("\n")
    if nb_lignes < 2:
        raise RuntimeError(
            f"{source_id} : export vide ({nb_lignes} ligne). "
            "Le filtre ou le libelle de region a peut-etre change cote HCP."
        )
    if nb_lignes >= 10000:
        print(
            f"    [ALERTE] {nb_lignes} lignes : on frole la limite serveur. "
            "Le filtre ne joue peut-etre plus son role."
        )

    fiche = fetcher.deposit_raw(
        contenu,
        source_id=source_id,
        description=extraction["description"],
        extension="csv",
        url=url,
        params=params,
    )
    fiche["lignes"] = nb_lignes
    return fiche


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — portail des resultats du RGPH 2024")
    print(f"Region : {config.REGION_LABEL_HCP}")
    print(f"Delai minimum entre requetes : {config.HTTP_MIN_DELAY_SECONDS}s")
    print("=" * 72)

    fetcher = PoliteFetcher()
    fiches = []
    echecs = []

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
