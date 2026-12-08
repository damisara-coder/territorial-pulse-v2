"""Tests de la saisie manuelle des nuitées.

Usage :
    python -m data_pipeline.tests.test_tourism_manuel

Ce qui est verifie, ce sont les REFUS autant que les acceptations : un
convertisseur de saisie manuelle ne vaut que par ce qu'il rejette. Une valeur
sans page de source, une destination a cheval, un identifiant inconnu doivent
etre ecartes et consignes, jamais devines.

SECURITE DES DONNEES : ``ROOT`` et ``RAW_DIR`` sont detournes vers un dossier
temporaire. Aucune valeur fabriquee ici ne peut atteindre le vrai modele de
saisie ni les livrables (regles 1 et 7).
"""

from __future__ import annotations

import csv
import sys
import tempfile
from pathlib import Path

from .. import config

COLONNES = ["destination_source", "territory_id", "nuitees", "annee",
            "page_pdf", "commentaire"]


def ecrire_saisie(dossier: Path, lignes: list[dict]) -> None:
    chemin = dossier / config.TOURISM_MANUAL_TEMPLATE
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLONNES, lineterminator="\n")
        w.writeheader()
        for l in lignes:
            w.writerow({c: l.get(c, "") for c in COLONNES})


def lancer(dossier: Path) -> tuple[int, list[dict]]:
    from ..scripts import extract_tourism_manuel

    raw = dossier / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    root_o, raw_o = config.ROOT, config.RAW_DIR
    config.ROOT, config.RAW_DIR = dossier, raw
    try:
        code = extract_tourism_manuel.main([])
    finally:
        config.ROOT, config.RAW_DIR = root_o, raw_o

    sorties = list(raw.glob("*nuitees-saisies*.csv"))
    if not sorties:
        return code, []
    with sorties[0].open(encoding="utf-8", newline="") as fh:
        return code, list(csv.DictReader(fh))


def test_saisie_valide(base: Path) -> None:
    d = base / "valide"; d.mkdir()
    ecrire_saisie(d, [
        {"destination_source": "tanger", "territory_id": "TNG-01",
         "nuitees": "1 560 000", "annee": "2024", "page_pdf": "12"},
        {"destination_source": "tetouan", "territory_id": "TNG-03",
         "nuitees": "402000", "annee": "2024", "page_pdf": "12"},
        {"destination_source": "al-hoceima", "territory_id": "TNG-08",
         "nuitees": "95000", "annee": "2024", "page_pdf": "13"},
    ])
    code, lignes = lancer(d)
    assert code == 0, f"echec inattendu (code {code})"
    assert len(lignes) == 3, f"{len(lignes)} lignes au lieu de 3"
    valeurs = {l["libelle_province"]: int(l[config.VALUE_LABEL]) for l in lignes}
    # Les espaces dans "1 560 000" doivent etre absorbes, pas faire echouer.
    assert valeurs["Tanger-Assilah"] == 1560000, valeurs
    print(f"  OK  saisie valide : 3 lignes, separateurs d'espaces absorbes")


def test_refus_sans_page(base: Path) -> None:
    """Une valeur sans page de source doit etre REFUSEE."""
    d = base / "sans_page"; d.mkdir()
    ecrire_saisie(d, [
        {"destination_source": "tanger", "territory_id": "TNG-01",
         "nuitees": "1560000", "annee": "2024", "page_pdf": "12"},
        {"destination_source": "larache", "territory_id": "TNG-05",
         "nuitees": "88000", "annee": "2024", "page_pdf": ""},
    ])
    code, lignes = lancer(d)
    assert code == 0
    provinces = {l["libelle_province"] for l in lignes}
    assert "Larache" not in provinces, "une valeur sans source a ete acceptee"
    assert len(lignes) == 1, f"{len(lignes)} lignes au lieu de 1"
    print("  OK  refus sans page_pdf : la valeur non tracable est ecartee")


def test_refus_destination_a_cheval(base: Path) -> None:
    """Une destination a cheval ne doit jamais etre attribuee."""
    d = base / "a_cheval"; d.mkdir()
    ecrire_saisie(d, [
        {"destination_source": "tanger", "territory_id": "TNG-01",
         "nuitees": "1560000", "annee": "2024", "page_pdf": "12"},
        {"destination_source": "tamuda-bay", "territory_id": "",
         "nuitees": "310000", "annee": "2024", "page_pdf": "12"},
    ])
    code, lignes = lancer(d)
    assert code == 0
    assert len(lignes) == 1, (
        f"{len(lignes)} lignes : une destination a cheval a ete attribuee"
    )
    print("  OK  refus destination a cheval : aucune repartition inventee")


def test_refus_annee_manquante(base: Path) -> None:
    d = base / "sans_annee"; d.mkdir()
    ecrire_saisie(d, [
        {"destination_source": "tanger", "territory_id": "TNG-01",
         "nuitees": "1560000", "annee": "", "page_pdf": "12"},
    ])
    code, lignes = lancer(d)
    assert code == 1, "une saisie sans annee ne doit rien produire"
    assert not lignes
    print("  OK  refus sans annee : rien n'est ecrit")


def test_modele_vide(base: Path) -> None:
    """Un modele non rempli ne doit rien produire, sans planter."""
    d = base / "vide"; d.mkdir()
    ecrire_saisie(d, [
        {"destination_source": "tanger", "territory_id": "TNG-01"},
        {"destination_source": "tetouan", "territory_id": "TNG-03"},
    ])
    code, lignes = lancer(d)
    assert code == 1, "un modele vide doit se signaler par un code non nul"
    assert not lignes, "rien ne doit etre ecrit"
    print("  OK  modele vide : marche a suivre affichee, rien d'ecrit")


def main() -> int:
    print("=" * 72)
    print("TESTS — saisie manuelle des nuitees")
    print("=" * 72)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        test_saisie_valide(base)
        test_refus_sans_page(base)
        test_refus_destination_a_cheval(base)
        test_refus_annee_manquante(base)
        test_modele_vide(base)
    print("-" * 72)
    print("Tous les tests passent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
