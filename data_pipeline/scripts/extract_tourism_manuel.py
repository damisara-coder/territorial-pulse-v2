"""Nuitées saisies à la main depuis les publications de l'Observatoire.

Usage :
    python -m data_pipeline.scripts.extract_tourism_manuel --modele
    python -m data_pipeline.scripts.extract_tourism_manuel

Pourquoi ce script existe
-------------------------
L'Observatoire du Tourisme publie les nuitées par destination, mais derrière
un compte. Le pipeline ne crée pas de compte à la place de quelqu'un, et
aucune source ouverte ne fournit l'équivalent récent. C'est exactement le cas
prévu par la règle 3 : on dit quel document télécharger, et la donnée est
saisie à la main.

Ce qui sépare une saisie sérieuse d'un chiffre inventé, c'est la traçabilité.
Chaque ligne saisie porte donc :

* la destination telle qu'elle est écrite dans le document ;
* le territoire auquel elle correspond, ou rien si elle est à cheval ;
* la valeur, l'année, la page du PDF et un commentaire libre.

Le script ne complète rien, ne répartit rien, n'extrapole rien. Il vérifie,
normalise et trace.

Les trois refus
---------------
1. Une destination à cheval sur deux provinces (Tamuda Bay) n'est **jamais**
   répartie : la ligne est ignorée et la raison est consignée.
2. Un territoire sans destination suivie (Fahs-Anjra, Ouezzane) reste vide :
   son absence est attendue, pas une anomalie.
3. Une ligne sans page de source est **refusée**. Une valeur dont on ne peut
   pas dire d'où elle vient n'a pas sa place dans le dataset.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .. import config

COLONNES_MODELE = [
    "destination_source",
    "territory_id",
    "nuitees",
    "annee",
    "page_pdf",
    "commentaire",
]

MARCHE_A_SUIVRE = f"""
    Aucune saisie trouvee.

    Marche a suivre :

      1. Creer un compte gratuit sur https://observatoiredutourisme.ma
         (lien "S'inscrire/Se connecter", en haut a droite)

      2. Telecharger la publication annuelle la plus recente :
         Publications > Rapports statistiques > Tableaux de bord nationaux
         -> "Tableau de Bord National decembre <annee>" (le cumul de
         decembre donne l'annee complete)
         ou Publications > Rapports statistiques > Tourisme en chiffres

      3. Generer le modele de saisie :
         python -m data_pipeline.scripts.extract_tourism_manuel --modele

      4. Ouvrir {config.TOURISM_MANUAL_TEMPLATE} et remplir UNE LIGNE PAR
         DESTINATION trouvee dans le PDF :
           - nuitees   : le nombre, sans espaces ni separateurs
           - annee     : l'annee du cumul
           - page_pdf  : le numero de page OBLIGATOIRE, c'est la tracabilite
           - commentaire : tout ce qui aide a relire plus tard

         Laisser vide ce qui n'est pas dans le document. Ne RIEN repartir
         ni estimer : une case vide est une reponse valable, un chiffre
         invente ne l'est pas.

      5. Relancer cette commande.
"""


def ecrire_modele() -> Path:
    """Ecrit un modele pre-rempli des destinations, valeurs vides."""
    chemin = config.ROOT / config.TOURISM_MANUAL_TEMPLATE
    chemin.parent.mkdir(parents=True, exist_ok=True)

    lignes = []
    for cle, tid in config.TOURISM_DESTINATIONS_MANUEL.items():
        if tid is None:
            commentaire = ("A CHEVAL sur plusieurs provinces : ne pas repartir. "
                           "Laisser territory_id vide, la ligne sera ignoree.")
        else:
            nom = config.TERRITORY_BY_ID[tid]["territory_name"]
            commentaire = f"-> {nom}"
        lignes.append({
            "destination_source": cle,
            "territory_id": tid or "",
            "nuitees": "",
            "annee": "",
            "page_pdf": "",
            "commentaire": commentaire,
        })

    for tid in config.TOURISM_SANS_DESTINATION:
        nom = config.TERRITORY_BY_ID[tid]["territory_name"]
        lignes.append({
            "destination_source": "",
            "territory_id": tid,
            "nuitees": "",
            "annee": "",
            "page_pdf": "",
            "commentaire": (f"{nom} : pas une destination suivie. Laisser vide "
                            "si le document n'en parle pas, c'est attendu."),
        })

    with chemin.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLONNES_MODELE, lineterminator="\n")
        writer.writeheader()
        writer.writerows(lignes)
    return chemin


def lire_saisie() -> tuple[list[dict], list[str]]:
    """Lit le modele rempli et valide chaque ligne."""
    chemin = config.ROOT / config.TOURISM_MANUAL_TEMPLATE
    if not chemin.exists():
        return [], ["modele absent"]

    with chemin.open(encoding="utf-8-sig", newline="") as fh:
        brutes = list(csv.DictReader(fh))

    retenues, problemes = [], []
    for i, ligne in enumerate(brutes, start=2):  # ligne 1 = en-tete
        tid = (ligne.get("territory_id") or "").strip()
        valeur = (ligne.get("nuitees") or "").strip().replace(" ", "").replace(" ", "")
        dest = (ligne.get("destination_source") or "").strip()

        if not valeur:
            continue  # rien saisi : silence, c'est une reponse valable

        if not tid:
            problemes.append(
                f"ligne {i} ({dest or 'sans destination'}) : valeur saisie sans "
                "territory_id. Une destination a cheval ne se repartit pas — "
                "ligne ignoree."
            )
            continue
        if tid not in config.TERRITORY_BY_ID:
            problemes.append(f"ligne {i} : territory_id inconnu {tid!r} — ignoree")
            continue

        try:
            nuitees = int(float(valeur))
        except ValueError:
            problemes.append(f"ligne {i} ({tid}) : valeur illisible {valeur!r} — ignoree")
            continue
        if nuitees < 0:
            problemes.append(f"ligne {i} ({tid}) : valeur negative — ignoree")
            continue

        annee = (ligne.get("annee") or "").strip()
        if not annee.isdigit():
            problemes.append(f"ligne {i} ({tid}) : annee manquante ou illisible — ignoree")
            continue

        page = (ligne.get("page_pdf") or "").strip()
        if not page:
            # Regle 2 : une valeur sans source n'entre pas dans le dataset.
            problemes.append(
                f"ligne {i} ({tid}) : page_pdf vide. Une valeur dont on ne peut "
                "pas dire d'ou elle vient est refusee — ligne ignoree."
            )
            continue

        retenues.append({
            "territory_id": tid,
            "destination_source": dest,
            "nuitees": nuitees,
            "annee": int(annee),
            "page_pdf": page,
            "commentaire": (ligne.get("commentaire") or "").strip(),
        })

    return retenues, problemes


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv

    print("=" * 72)
    print("TOURISME — saisie manuelle tracee")
    print("=" * 72)

    if "--modele" in argv:
        chemin = ecrire_modele()
        print(f"  modele ecrit : {config.TOURISM_MANUAL_TEMPLATE}")
        print(f"  {len(config.TOURISM_DESTINATIONS_MANUEL)} destinations + "
              f"{len(config.TOURISM_SANS_DESTINATION)} territoires sans destination")
        print()
        print("  Remplis les colonnes nuitees, annee et page_pdf, puis relance")
        print("  la commande sans --modele.")
        return 0

    retenues, problemes = lire_saisie()

    if not retenues:
        for p in problemes:
            print(f"  [IGNORE] {p}")
        print(MARCHE_A_SUIVRE)
        return 1

    annees = sorted({r["annee"] for r in retenues})
    libelle = (f"Nuitees en etablissements classes "
               f"{', '.join(str(a) for a in annees)}")

    print(f"  {'id':8s} {'territoire':16s} {'nuitees':>12s} {'annee':>6s} {'page':>6s}")
    lignes_sortie = []
    for r in sorted(retenues, key=lambda x: x["territory_id"]):
        t = config.TERRITORY_BY_ID[r["territory_id"]]
        lignes_sortie.append({
            "libelle_region": config.REGION_LABEL_HCP,
            "libelle_province": t["hcp_label"],
            "indicateur": libelle,
            config.VALUE_LABEL: r["nuitees"],
            "annee": r["annee"],
        })
        print(f"  {r['territory_id']:8s} {t['territory_name']:16s} "
              f"{r['nuitees']:12,} {r['annee']:6d} {r['page_pdf']:>6s}".replace(",", " "))

    couverture = len(lignes_sortie)
    total = len(config.TERRITORIES)
    print()
    print(f"  Couverture : {couverture}/{total} territoires "
          f"({couverture / total:.0%})")
    if couverture / total >= 0.5:
        print("  Seuil de 50 % atteint : le pilier tourisme peut etre active.")
    else:
        print("  Sous le seuil de 50 % : le pilier tourisme restera desactive.")

    if problemes:
        print()
        print("  LIGNES IGNOREES :")
        for p in problemes:
            print(f"    - {p}")

    manquants = sorted({t["territory_id"] for t in config.TERRITORIES}
                       - {r["territory_id"] for r in retenues})
    if manquants:
        attendus = [m for m in manquants if m in config.TOURISM_SANS_DESTINATION]
        autres = [m for m in manquants if m not in config.TOURISM_SANS_DESTINATION]
        if attendus:
            print(f"  Absents attendus (pas des destinations suivies) : {attendus}")
        if autres:
            print(f"  Absents a expliquer : {autres}")

    aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    nom = f"{config.TOURISM_MANUAL_SOURCE_ID}__nuitees-saisies__{aujourdhui}.csv"
    chemin = config.RAW_DIR / nom
    # La colonne "annee" voyage avec les valeurs : ce millesime vient du
    # document saisi, pas d'une constante du code. Sans elle, le contrat
    # recevrait une valeur sans annee, ce que le controle C06 refuse.
    colonnes = ["libelle_region", "libelle_province", "indicateur",
                config.VALUE_LABEL, "annee"]
    with chemin.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=colonnes, lineterminator="\n")
        writer.writeheader()
        writer.writerows(lignes_sortie)

    (config.RAW_DIR / f"{nom}.provenance.json").write_text(
        json.dumps({
            "source_id": config.TOURISM_MANUAL_SOURCE_ID,
            "fichier": nom,
            "organisme": "Observatoire du Tourisme",
            "methode_acces": "saisie manuelle depuis une publication PDF "
                             "(compte requis, telechargement non automatisable)",
            "date_saisie": aujourdhui,
            "annees": annees,
            "couverture": f"{couverture}/{total}",
            "lignes": retenues,
            "lignes_ignorees": problemes,
            "limites": [
                "Etablissements d'hebergement CLASSES uniquement : exclut "
                "locations entre particuliers, maisons d'hotes non classees et "
                "hebergement informel. Sous-estime les zones rurales.",
                "Maille 'destination touristique', pas 'province'. Une "
                "destination a cheval sur deux provinces n'est jamais repartie.",
                "Saisie manuelle : chaque valeur porte sa page de PDF, mais une "
                "relecture humaine reste recommandee avant publication.",
            ],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print()
    print("-" * 72)
    print(f"  ecrit : {nom}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
