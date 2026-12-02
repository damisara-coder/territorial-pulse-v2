"""Test du convertisseur d'export Earth Engine.

Usage :
    python -m data_pipeline.tests.test_viirs_gee

On ne peut pas lancer Earth Engine depuis ici : il faut un compte et un
navigateur. On fabrique donc un export au format que leur tache produit, et
on verifie que le convertisseur le lit, le normalise et signale ce qu'il doit
signaler.

SECURITE DES DONNEES : ``RAW_DIR`` est detourne vers un dossier temporaire le
temps du test. Aucune valeur fabriquee ne peut atteindre data/raw/ ni
data/processed/ (regles 1 et 7).
"""

from __future__ import annotations

import csv
import sys
import tempfile
from pathlib import Path

from .. import config

# Valeurs plausibles, uniquement pour verifier la mecanique.
RADIANCES = {
    "TNG-01": 24.8, "TNG-02": 11.2, "TNG-03": 9.7, "TNG-04": 6.3,
    "TNG-05": 5.1, "TNG-06": 2.4, "TNG-07": 1.9, "TNG-08": 3.6,
}


def fabriquer_export(dossier: Path, *, manquant: str | None = None,
                     peu_de_pixels: str | None = None) -> Path:
    """Ecrit un CSV au format de la tache Earth Engine."""
    chemin = dossier / "VIIRS-GEE-V22__radiance-zonale__2026-12-02.csv"
    with chemin.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["system:index", "territory_id", "territory_name", "mean", "count", ".geo"])
        for t in config.TERRITORIES:
            tid = t["territory_id"]
            if tid == manquant:
                continue
            pixels = 7 if tid == peu_de_pixels else 4200
            w.writerow(["0", tid, t["territory_name"], RADIANCES[tid], pixels, ""])
    return chemin


def lire_sortie(dossier: Path) -> list[dict]:
    sorties = list(dossier.glob("*.normalise.csv"))
    assert sorties, "aucun fichier normalise produit"
    with sorties[0].open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_conversion_complete(base: Path) -> None:
    from ..scripts import extract_viirs_gee

    dossier = base / "complet"
    dossier.mkdir()
    fabriquer_export(dossier)

    origine = config.RAW_DIR
    config.RAW_DIR = dossier
    try:
        code = extract_viirs_gee.main()
    finally:
        config.RAW_DIR = origine

    assert code == 0, f"le convertisseur a echoue (code {code})"
    lignes = lire_sortie(dossier)
    assert len(lignes) == len(config.TERRITORIES), (
        f"{len(lignes)} lignes pour {len(config.TERRITORIES)} territoires"
    )

    # Les colonnes doivent etre celles que la transformation attend.
    attendues = {"libelle_region", "libelle_province", "indicateur", config.VALUE_LABEL}
    assert set(lignes[0]) == attendues, f"colonnes inattendues : {set(lignes[0])}"

    # Les valeurs doivent arriver intactes, rattachees au bon territoire.
    par_province = {l["libelle_province"]: float(l[config.VALUE_LABEL]) for l in lignes}
    for t in config.TERRITORIES:
        attendu = RADIANCES[t["territory_id"]]
        trouve = par_province[t["hcp_label"]]
        assert abs(trouve - attendu) < 1e-6, (
            f"{t['territory_id']} : {trouve} au lieu de {attendu}"
        )
    print(f"  OK  conversion complete : {len(lignes)}/8 territoires, valeurs intactes")


def test_territoire_absent(base: Path) -> None:
    """Un territoire manquant ne doit pas faire echouer le reste."""
    from ..scripts import extract_viirs_gee

    dossier = base / "incomplet"
    dossier.mkdir()
    fabriquer_export(dossier, manquant="TNG-04")

    origine = config.RAW_DIR
    config.RAW_DIR = dossier
    try:
        code = extract_viirs_gee.main()
    finally:
        config.RAW_DIR = origine

    assert code == 0, "un territoire absent ne doit pas tout faire echouer"
    lignes = lire_sortie(dossier)
    assert len(lignes) == 7, f"{len(lignes)} lignes au lieu de 7"
    provinces = {l["libelle_province"] for l in lignes}
    absent = config.TERRITORY_BY_ID["TNG-04"]["hcp_label"]
    assert absent not in provinces, "le territoire absent ne doit pas etre invente"
    print("  OK  territoire absent : 7/8 lignes, aucune valeur inventee")


def test_sans_export(base: Path) -> None:
    """Sans export, le script doit expliquer quoi faire, pas planter."""
    from ..scripts import extract_viirs_gee

    dossier = base / "vide"
    dossier.mkdir()

    origine = config.RAW_DIR
    config.RAW_DIR = dossier
    try:
        code = extract_viirs_gee.main()
    finally:
        config.RAW_DIR = origine

    assert code == 1, "l'absence d'export doit se signaler par un code non nul"
    assert not list(dossier.glob("*.csv")), "rien ne doit etre ecrit"
    print("  OK  sans export : marche a suivre affichee, rien d'ecrit")


def main() -> int:
    print("=" * 72)
    print("TESTS — convertisseur d'export Earth Engine")
    print("=" * 72)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        test_conversion_complete(base)
        print()
        test_territoire_absent(base)
        print()
        test_sans_export(base)
    print("-" * 72)
    print("Tous les tests passent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
