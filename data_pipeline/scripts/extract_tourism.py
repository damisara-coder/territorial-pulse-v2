"""Nuitees touristiques par destination, depuis data.gov.ma.

Usage :
    python -m data_pipeline.scripts.extract_tourism

Ce script produit tres peu de donnees, et c'est normal : **une seule des huit
entites du perimetre figure dans la source**. Il est ecrit quand meme, parce
qu'une lacune mesuree et tracee vaut mieux qu'une lacune supposee.

Ce qu'il faut savoir avant de lire les chiffres produits
--------------------------------------------------------
1. La source liste **12 destinations touristiques**, pas les 75 provinces du
   Maroc. Pour Tanger-Tetouan-Al Hoceima, seule Tanger-Assilah y figure.
   Tetouan, Chefchaouen, Al Hoceima, Larache, Ouezzane, Fahs-Anjra et
   M'diq-Fnideq n'y sont pas : ce ne sont pas des destinations suivies.
2. Le fichier s'arrete en 2020. L'annee retenue est **2019**, la derniere
   representative : 2020 est l'annee de la pandemie, avec -71 % de nuitees.
3. Le perimetre est celui des etablissements **classes** uniquement. Il
   exclut les locations entre particuliers, les maisons d'hotes non classees
   et tout l'hebergement informel — ce qui sous-estime structurellement les
   zones rurales, donc precisement les territoires deja absents.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone

from .. import config
from ..fetcher import PoliteFetcher


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — nuitees touristiques par destination")
    print(f"Source : data.gov.ma (ODbL)  |  annee retenue : {config.TOURISM_YEAR}")
    print("=" * 72)

    try:
        import openpyxl
    except ImportError:
        print("  [ECHEC] openpyxl absent.")
        print("  pip install -r data_pipeline/requirements.txt")
        return 1

    fetcher = PoliteFetcher()
    contenu = fetcher.get_bytes(config.TOURISM_URL)

    aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fetcher.deposit_raw(
        contenu,
        source_id=config.TOURISM_SOURCE_ID,
        description="nuitees-par-destination",
        extension="xlsx",
        url=config.TOURISM_URL,
        params={"licence": "ODbL", "periode_fichier": "2012-2020"},
    )

    import io

    classeur = openpyxl.load_workbook(io.BytesIO(contenu), data_only=True)
    feuille = classeur[classeur.sheetnames[0]]
    lignes_brutes = list(feuille.iter_rows(values_only=True))
    if not lignes_brutes:
        print("  [ECHEC] classeur vide")
        return 1

    entete = [str(c).strip() if c is not None else "" for c in lignes_brutes[0]]
    try:
        colonne = entete.index(str(config.TOURISM_YEAR))
    except ValueError:
        annees = [c for c in entete[1:] if c]
        print(f"  [ECHEC] annee {config.TOURISM_YEAR} absente. Disponibles : {annees}")
        return 1
    print(f"  Annees disponibles : {', '.join(c for c in entete[1:] if c)}")

    lignes, destinations_ignorees = [], []
    for brute in lignes_brutes[1:]:
        nom = brute[0]
        if nom is None:
            continue
        cle = config.normalize(str(nom))
        territory_id = config.TOURISM_DESTINATIONS.get(cle)
        if territory_id is None:
            destinations_ignorees.append(str(nom).strip())
            continue
        valeur = brute[colonne]
        if valeur is None:
            print(f"    [ALERTE] {territory_id} : valeur vide pour {config.TOURISM_YEAR}")
            continue
        territoire = config.TERRITORY_BY_ID[territory_id]
        lignes.append({
            "libelle_region": config.REGION_LABEL_HCP,
            "libelle_province": territoire["hcp_label"],
            "indicateur": f"Nuitees en etablissements classes {config.TOURISM_YEAR}",
            config.VALUE_LABEL: int(valeur),
        })
        print(f"    {territory_id}  {territoire['territory_name']:16s} {int(valeur):>10,} nuitees"
              .replace(",", " "))

    if destinations_ignorees:
        # Regle 5 : on dit ce qu'on laisse de cote, et pourquoi.
        print(f"  Destinations hors perimetre MVP, ignorees ({len(destinations_ignorees)}) :")
        print(f"    {', '.join(destinations_ignorees)}")

    manquants = [
        t["territory_id"] for t in config.TERRITORIES
        if t["territory_id"] not in config.TOURISM_DESTINATIONS.values()
    ]
    print(f"  Couverture : {len(lignes)}/{len(config.TERRITORIES)} territoires")
    print(f"  Absents de la source : {', '.join(manquants)}")

    if not lignes:
        print("  [ECHEC] aucune valeur retenue")
        return 1

    nom_csv = f"{config.TOURISM_SOURCE_ID}__nuitees-zonales__{aujourdhui}.csv"
    chemin = config.RAW_DIR / nom_csv
    colonnes = ["libelle_region", "libelle_province", "indicateur", config.VALUE_LABEL]
    with chemin.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes, lineterminator="\n")
        writer.writeheader()
        writer.writerows(lignes)

    (config.RAW_DIR / f"{nom_csv}.provenance.json").write_text(
        json.dumps({
            "source_id": config.TOURISM_SOURCE_ID,
            "fichier": nom_csv,
            "url": config.TOURISM_URL,
            "licence": "Open Data Commons Open Database License (ODbL)",
            "date_extraction": aujourdhui,
            "annee_retenue": config.TOURISM_YEAR,
            "annees_disponibles": [c for c in entete[1:] if c],
            "destinations_source": len(lignes_brutes) - 1,
            "territoires_couverts": len(lignes),
            "territoires_absents": manquants,
            "limites": [
                "Maille 'destination touristique', pas 'province'.",
                "Etablissements classes uniquement : exclut locations entre "
                "particuliers, maisons d'hotes non classees et hebergement informel.",
                f"Annee {config.TOURISM_YEAR}, soit un decalage avec les indicateurs "
                "2024. 2020 existe mais est l'annee de la pandemie (-71 %).",
            ],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("-" * 72)
    print(f"  ecrit : {chemin.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
