"""Tests de l'export Excel du jeu de donnees consolide.

Usage :
    python -m data_pipeline.tests.test_export_excel

Verifie la structure des 8 onglets, les formules cles, le maintien des valeurs
absentes a None (jamais 0, regle 1) et l'absence de donnees fictives (regle 7).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from ..scripts import export_excel


def test_export_excel_structure_and_rules() -> None:
    import openpyxl

    with tempfile.TemporaryDirectory() as tmp:
        out_path = Path(tmp) / "test_jeu_de_donnees.xlsx"
        export_excel.generate_workbook(out_path)
        assert out_path.exists()

        wb = openpyxl.load_workbook(out_path, data_only=False)
        assert wb.sheetnames == [
            "01_Vue_Ensemble",
            "02_Donnees_Territoriales",
            "03_Expositions_Crash_Test",
            "04_VIIRS_et_Ratios",
            "05_Referentiel_Territoires",
            "06_Dictionnaire_Donnees",
            "07_Sources_et_Tracabilite",
            "08_Controle_Qualite",
        ]

        # 02_Donnees_Territoriales : 20 colonnes du contrat, manquants = None
        ws_main = wb["02_Donnees_Territoriales"]
        headers = [ws_main.cell(1, c).value for c in range(1, 21)]
        assert headers[:5] == ["territory_id", "region", "territory_name", "admin_code", "year"]
        assert headers[5:10] == [
            "unemployment_rate",
            "population",
            "establishment_count",
            "tourism_activity",
            "night_lights",
        ]
        for r in range(2, 10):
            assert ws_main.cell(r, 4).value is None  # admin_code reste None
            if r >= 3:
                assert ws_main.cell(r, 9).value is None  # tourism_activity TNG-02..08 reste None
            assert ws_main.cell(r, 10).value is not None  # night_lights 8/8 rempli

        # 01_Vue_Ensemble : formules pointent sur les bonnes plages
        ws_ov = wb["01_Vue_Ensemble"]
        formulas = [ws_ov.cell(r, 2).value for r in range(15, 23)]
        assert "=SUM('03_Expositions_Crash_Test'!I6:I13)" in formulas
        assert "=COUNTIF('08_Controle_Qualite'!C6:C13,\"pass\")" in formulas
        assert "=COUNT('02_Donnees_Territoriales'!F2:J9)" in formulas

        # 03_Expositions_Crash_Test : aucune valeur fictive et formules totales presentes
        ws_exp = wb["03_Expositions_Crash_Test"]
        assert ws_exp.cell(14, 7).value == "=SUM(G6:G13)"
        assert ws_exp.cell(14, 9).value == "=SUM(I6:I13)"

        # Regle 7 : aucune donnee fictive
        for name in wb.sheetnames:
            ws = wb[name]
            for r in range(1, ws.max_row + 1):
                for c in range(1, ws.max_column + 1):
                    val = ws.cell(r, c).value
                    if isinstance(val, str):
                        assert "MOCK" not in val


def main() -> int:
    test_export_excel_structure_and_rules()
    print("[OK] test_export_excel : structure, formules et regles validees.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
