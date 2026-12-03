"""Expositions aux chocs extérieurs — entrées du crash-test géopolitique.

Usage :
    python -m data_pipeline.scripts.extract_exposure

Produit :
    data/processed/exposure_data.json
    data/processed/exposure_data.csv

Ce que ce module fait, et surtout ce qu'il ne fait pas
------------------------------------------------------
Le crash-test propose six canaux d'exposition. **Un seul est calibrable avec
des donnees reelles au niveau provincial** : la demande europeenne, approchee
par la dependance a l'industrie. Les cinq autres sont declares non couverts,
avec leur raison, dans ``config.EXPOSURE_CANAUX``.

Ce module ne produit donc PAS une matrice d'exposition complete. Il fournit
les seules colonnes que les donnees publiques permettent d'etayer, et laisse
les autres vides. Remplir les cinq canaux manquants avec des valeurs
plausibles leur donnerait l'apparence de mesures officielles : une hypothese
assumee par l'analyste est plus honnete, et c'est ce que prevoit le document
de cadrage du crash-test.

Deux precautions sur ce qui est produit
---------------------------------------
1. **Ce sont des proxies.** Le recensement economique ne dit pas si un
   etablissement exporte. Une forte part d'emploi industriel rend une
   province *probablement* plus sensible a la demande europeenne ; elle ne le
   demontre pas.
2. **Les valeurs ne sont pas normalisees.** Ce sont des parts, deja comprises
   entre 0 et 1 et comparables entre provinces. La normalisation min-max
   evoquee dans le cadrage est un choix de modele : elle appartient a
   analytics, pas a la couche donnees. Un min-max calcule ici changerait de
   resultat si une province etait ajoutee.
"""

from __future__ import annotations

import collections
import csv
import io
import json
import sys
from datetime import datetime, timezone

from .. import config
from ..fetcher import PoliteFetcher


def _emploi_par_cle(fetcher: PoliteFetcher, dataset_id: int, colonne: str) -> dict:
    """Emploi permanent par province, ventile selon `colonne`.

    Renvoie {libelle_province_ou_vide: {cle: valeur}}. La cle vide correspond
    a la ligne regionale, conservee pour le controle de coherence.
    """
    brut = fetcher.post_chart_data(
        config.RGPH_BASE,
        dataset_id=dataset_id,
        columns=["libelle_province", colonne, "indicateurs"],
        value_column="valeurs",
        value_label=config.VALUE_LABEL,
        filters=[
            {"col": "libelle_region", "op": "IN", "val": [config.REGION_LABEL_HCP]},
            {"col": "libelle_commune", "op": "IS NULL"},
            {"col": "indicateurs", "op": "IN", "val": [config.EXPOSURE_EMPLOI_LABEL]},
        ],
        row_limit=config.RGPH_ROW_LIMIT,
    )
    lignes = list(csv.DictReader(io.StringIO(brut.decode("utf-8"))))
    resultat: dict[str, dict[str, float]] = collections.defaultdict(dict)
    for ligne in lignes:
        province = (ligne.get("libelle_province") or "").strip()
        cle = (ligne.get(colonne) or "").strip()
        valeur = ligne.get(config.VALUE_LABEL)
        try:
            resultat[province][cle] = float(valeur) if valeur not in (None, "") else 0.0
        except ValueError:
            continue
    return resultat, brut


def main() -> int:
    print("=" * 72)
    print("EXTRACTION — expositions aux chocs exterieurs")
    print(f"Canaux couverts : "
          f"{sum(1 for c in config.EXPOSURE_CANAUX.values() if c['couvert'])}"
          f"/{len(config.EXPOSURE_CANAUX)}")
    print("=" * 72)

    fetcher = PoliteFetcher()
    aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    print("  -> emploi permanent par secteur")
    secteurs, brut_secteurs = _emploi_par_cle(
        fetcher, config.EXPOSURE_DATASET_SECTEURS, "secteurs"
    )
    fetcher.deposit_raw(
        brut_secteurs, source_id="HCP-CEE-2024", description="emploi-par-secteur",
        extension="csv", url=f"{config.RGPH_BASE}/api/v1/chart/data",
        params={"dataset_id": config.EXPOSURE_DATASET_SECTEURS},
    )

    print("  -> emploi permanent par taille d'etablissement")
    tailles, brut_tailles = _emploi_par_cle(
        fetcher, config.EXPOSURE_DATASET_TAILLES, "classes_demploi_permanent"
    )
    fetcher.deposit_raw(
        brut_tailles, source_id="HCP-CEE-2024", description="emploi-par-taille",
        extension="csv", url=f"{config.RGPH_BASE}/api/v1/chart/data",
        params={"dataset_id": config.EXPOSURE_DATASET_TAILLES},
    )

    # -- assemblage ------------------------------------------------------
    territoires, avertissements = [], []
    # Totaux NON arrondis, gardes a part pour le controle de coherence.
    # Additionner des totaux deja arrondis fait perdre jusqu'a un emploi par
    # province, ce qui fabrique un faux ecart avec le chiffre regional.
    totaux_exacts: list[float] = []
    print()
    print(f"  {'territoire':18s} {'part industrie':>15s} {'part 200+':>11s}")

    for t in config.TERRITORIES:
        cle = config.normalize(t["hcp_label"])
        # Rapprochement par cle normalisee, jamais par egalite de chaines.
        sect = next((v for k, v in secteurs.items()
                     if k and config.normalize(k) == cle), None)
        tail = next((v for k, v in tailles.items()
                     if k and config.normalize(k) == cle), None)

        expositions: dict[str, float | None] = {k: None for k in config.EXPOSURE_KEYS}
        brut: dict[str, float | None] = {}

        if sect:
            total = sum(sect.values())
            industrie = sect.get(config.EXPOSURE_SECTEUR_INDUSTRIE, 0.0)
            brut["industrial_employment"] = round(industrie)
            brut["total_permanent_employment"] = round(total)
            totaux_exacts.append(total)
            if total > 0:
                expositions["industrial_employment_share"] = round(industrie / total, 4)
            else:
                avertissements.append(
                    f"{t['territory_id']} : emploi total nul, part industrielle "
                    "impossible a calculer"
                )
        else:
            avertissements.append(f"{t['territory_id']} : absent du jeu 'secteurs'")

        if tail:
            total_t = sum(tail.values())
            grands = sum(v for k, v in tail.items()
                         if k in config.EXPOSURE_CLASSES_GRANDES)
            brut["large_establishment_employment"] = round(grands)
            if total_t > 0:
                # ATTENTION : 0.0 est ici une valeur MESUREE, pas une absence.
                # Trois provinces n'ont aucun emploi en etablissement de 200+.
                expositions["large_establishment_employment_share"] = round(
                    grands / total_t, 4
                )
        else:
            avertissements.append(f"{t['territory_id']} : absent du jeu 'tailles'")

        sources = {
            k: ("HCP-CEE-2024" if expositions[k] is not None else None)
            for k in config.EXPOSURE_KEYS
        }
        annees = {
            k: (config.EXPOSURE_YEAR if expositions[k] is not None else None)
            for k in config.EXPOSURE_KEYS
        }

        territoires.append({
            "territory_id": t["territory_id"],
            "region": config.REGION_DISPLAY,
            "territory_name": t["territory_name"],
            "year": config.EXPOSURE_YEAR,
            "exposure": expositions,
            "sources": sources,
            "exposure_years": annees,
            "raw_counts": brut,
        })

        pi = expositions["industrial_employment_share"]
        pg = expositions["large_establishment_employment_share"]
        print(f"  {t['territory_name']:18s} "
              f"{(f'{pi:.1%}' if pi is not None else '-'):>15s} "
              f"{(f'{pg:.1%}' if pg is not None else '-'):>11s}")

    # -- controle de coherence ------------------------------------------
    region_sect = secteurs.get("", {})
    coherence = None
    if region_sect:
        total_region = sum(region_sect.values())
        somme_prov = sum(totaux_exacts)
        ecart = somme_prov - total_region
        coherence = {
            "indicator": "total_permanent_employment",
            "sum_of_provinces": somme_prov,
            "region_value_published": total_region,
            "difference": ecart,
            "status": "pass" if abs(ecart) < 1 else "warn",
        }
        print()
        print(f"  Coherence : somme des provinces {somme_prov:,} contre total "
              f"regional {total_region:,.0f} -> {coherence['status'].upper()}"
              .replace(",", " "))

    # -- ecriture --------------------------------------------------------
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    document = {
        "metadata": {
            "dataset_version": config.DATASET_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "region_scope": [config.REGION_DISPLAY],
            "reference_year": config.EXPOSURE_YEAR,
            "exposure_keys": list(config.EXPOSURE_KEYS),
            "is_mock": False,
            "avertissement": (
                "Proxies, pas des mesures d'exposition. Le recensement economique "
                "ne dit pas si un etablissement exporte. Valeurs NON normalisees : "
                "la normalisation est un choix de modele, elle appartient a analytics."
            ),
        },
        "channels": config.EXPOSURE_CANAUX,
        "consistency_check": coherence,
        "territories": territoires,
    }
    chemin_json = config.PROCESSED_DIR / "exposure_data.json"
    chemin_json.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    colonnes = (
        ["territory_id", "region", "territory_name", "year"]
        + list(config.EXPOSURE_KEYS)
        + ["industrial_employment", "large_establishment_employment",
           "total_permanent_employment"]
        + [f"src_{k}" for k in config.EXPOSURE_KEYS]
    )
    chemin_csv = config.PROCESSED_DIR / "exposure_data.csv"
    with chemin_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes, lineterminator="\n")
        writer.writeheader()
        for t in territoires:
            ligne = {
                "territory_id": t["territory_id"],
                "region": t["region"],
                "territory_name": t["territory_name"],
                "year": t["year"],
            }
            for k in config.EXPOSURE_KEYS:
                v = t["exposure"][k]
                ligne[k] = "" if v is None else v
                ligne[f"src_{k}"] = t["sources"][k] or ""
            for k in ("industrial_employment", "large_establishment_employment",
                      "total_permanent_employment"):
                v = t["raw_counts"].get(k)
                ligne[k] = "" if v is None else v
            writer.writerow(ligne)

    print("-" * 72)
    print(f"  ecrit : {chemin_json.relative_to(config.ROOT)}")
    print(f"  ecrit : {chemin_csv.relative_to(config.ROOT)}")
    non_couverts = [c["libelle"] for c in config.EXPOSURE_CANAUX.values()
                    if not c["couvert"]]
    print(f"  Canaux NON couverts, laisses aux hypotheses d'analytics :")
    for c in non_couverts:
        print(f"    - {c}")
    if avertissements:
        print("  AVERTISSEMENTS :")
        for a in avertissements:
            print(f"    - {a}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
