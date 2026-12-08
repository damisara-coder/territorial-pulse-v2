"""Exporte le jeu de donnees consolide au format Excel (.xlsx).

Usage :
    python -m data_pipeline.scripts.export_excel
    python -m data_pipeline.scripts.export_excel --output chemin/fichier.xlsx

Produit :
    data/processed/territorial_pulse_jeu_de_donnees.xlsx

Ce classeur rassemble en un seul livrable auditable toutes les donnees reelles
produites par le perimetre Data Engineering :
  1. 01_Vue_Ensemble             : synthese, couverture, formules KPI et regles
  2. 02_Donnees_Territoriales    : table principale (20 colonnes du contrat)
  3. 03_Expositions_Crash_Test   : expositions sectorielles et 6 canaux
  4. 04_VIIRS_et_Ratios          : details pixels VIIRS GEE et ratios derives
  5. 05_Referentiel_Territoires  : referentiel officiel des 8 territoires + geo
  6. 06_Dictionnaire_Donnees     : dictionnaire complet des variables
  7. 07_Sources_et_Tracabilite   : catalogue des sources et empreintes SHA-256
  8. 08_Controle_Qualite         : 8 controles, coherence regionale et lacunes

Regles respectees :
  - Regle 1 : aucune valeur inventee (une case absente reste vide, jamais 0).
  - Regle 2 : tracabilite complete jusqu'aux fiches de provenance.
  - Regle 7 : aucune donnee fictive (data/mock/) dans ce livrable.
  - Regle 8 : limites d'interpretation affichees explicitement.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import config

DEFAULT_OUTPUT = config.PROCESSED_DIR / "territorial_pulse_jeu_de_donnees.xlsx"
GEO_REF_PATH = config.ROOT / "backend" / "reference" / "geo" / "tta_provinces.geojson"

INDICATOR_META: dict[str, dict[str, str]] = {
    "unemployment_rate": {
        "label": "Taux de chômage (recensement RGPH)",
        "unit": "%",
        "type": "float",
        "domain": "0 – 100",
        "num_fmt": "0.0",
    },
    "population": {
        "label": "Population municipale",
        "unit": "habitants",
        "type": "int",
        "domain": "> 0",
        "num_fmt": "#,##0",
    },
    "establishment_count": {
        "label": "Établissements à but lucratif",
        "unit": "unités",
        "type": "int",
        "domain": ">= 0",
        "num_fmt": "#,##0",
    },
    "tourism_activity": {
        "label": "Nuitées touristiques (EHTC classés)",
        "unit": "nuitées",
        "type": "int",
        "domain": ">= 0",
        "num_fmt": "#,##0",
    },
    "night_lights": {
        "label": "Radiance nocturne moyenne (VIIRS)",
        "unit": "nW·cm⁻²·sr⁻¹",
        "type": "float",
        "domain": ">= 0",
        "num_fmt": "0.0000",
    },
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Fichier requis introuvable : {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _load_optional_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _load_geo_reference() -> dict[str, dict[str, Any]]:
    data = _load_optional_json(GEO_REF_PATH)
    out: dict[str, dict[str, Any]] = {}
    for feat in data.get("features", []):
        props = feat.get("properties", {})
        tid = props.get("territory_id")
        if tid:
            out[tid] = props
    return out


def _load_provenance_files() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(config.RAW_DIR.glob("*.provenance.json")):
        doc = _load_optional_json(path)
        doc["_provenance_file"] = path.name
        records.append(doc)
    return records


def _styles():
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    thin = Side(border_style="thin", color="CBD5E1")
    med_bottom = Side(border_style="medium", color="1E3A5F")
    border_cell = Border(left=thin, right=thin, top=thin, bottom=thin)
    border_total = Border(top=thin, bottom=med_bottom, left=thin, right=thin)

    return {
        "title_fill": PatternFill("solid", fgColor="1E3A5F"),
        "title_font": Font(name="Calibri", size=14, bold=True, color="FFFFFF"),
        "subtitle_font": Font(name="Calibri", size=10, italic=True, color="E2E8F0"),
        "section_fill": PatternFill("solid", fgColor="E2E8F0"),
        "section_font": Font(name="Calibri", size=11, bold=True, color="0F172A"),
        "header_fill": PatternFill("solid", fgColor="2B4C7E"),
        "header_font": Font(name="Calibri", size=10, bold=True, color="FFFFFF"),
        "zebra_fill": PatternFill("solid", fgColor="F8FAFC"),
        "white_fill": PatternFill("solid", fgColor="FFFFFF"),
        "missing_fill": PatternFill("solid", fgColor="F1F5F9"),
        "total_fill": PatternFill("solid", fgColor="EEF2F7"),
        "ok_fill": PatternFill("solid", fgColor="DCFCE7"),
        "ok_font": Font(name="Calibri", size=10, bold=True, color="166534"),
        "warn_fill": PatternFill("solid", fgColor="FEF3C7"),
        "warn_font": Font(name="Calibri", size=10, bold=True, color="92400E"),
        "bad_fill": PatternFill("solid", fgColor="FEE2E2"),
        "bad_font": Font(name="Calibri", size=10, bold=True, color="991B1B"),
        "body_font": Font(name="Calibri", size=10, color="0F172A"),
        "bold_font": Font(name="Calibri", size=10, bold=True, color="0F172A"),
        "muted_font": Font(name="Calibri", size=9, italic=True, color="475569"),
        "border": border_cell,
        "border_total": border_total,
        "align_left": Alignment(horizontal="left", vertical="center", wrap_text=True),
        "align_center": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "align_right": Alignment(horizontal="right", vertical="center", wrap_text=True),
    }


def _add_banner(ws, title: str, subtitle: str, col_count: int, st: dict) -> int:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)
    c1 = ws.cell(1, 1, title)
    c2 = ws.cell(2, 1, subtitle)
    c1.fill = st["title_fill"]
    c1.font = st["title_font"]
    c1.alignment = st["align_left"]
    c2.fill = st["title_fill"]
    c2.font = st["subtitle_font"]
    c2.alignment = st["align_left"]
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 18
    return 4


def _add_section_title(ws, row: int, text: str, col_count: int, st: dict) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=col_count)
    cell = ws.cell(row, 1, text)
    cell.fill = st["section_fill"]
    cell.font = st["section_font"]
    cell.alignment = st["align_left"]
    ws.row_dimensions[row].height = 22
    return row + 1


def _write_table_headers(ws, row: int, headers: list[str], st: dict) -> int:
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row, col_idx, header)
        cell.fill = st["header_fill"]
        cell.font = st["header_font"]
        cell.alignment = st["align_center"]
        cell.border = st["border"]
    ws.row_dimensions[row].height = 24
    return row + 1


def _style_data_cell(cell, value: Any, st: dict, zebra: bool, num_fmt: str | None = None):
    cell.font = st["body_font"]
    cell.border = st["border"]
    if value is None or value == "":
        cell.fill = st["missing_fill"]
        cell.alignment = st["align_center"]
    else:
        cell.fill = st["zebra_fill"] if zebra else st["white_fill"]
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.startswith("=")):
            cell.alignment = st["align_right"]
            if num_fmt:
                cell.number_format = num_fmt
        else:
            cell.alignment = st["align_left"]


def _autofit_columns(ws, min_width: int = 12, max_width: int = 58) -> None:
    from openpyxl.utils import get_column_letter

    for col_idx in range(1, ws.max_column + 1):
        letter = get_column_letter(col_idx)
        max_len = 0
        for row_idx in range(1, ws.max_row + 1):
            cell = ws.cell(row_idx, col_idx)
            # Ignore merged banner/section rows so they don't blow up col A width.
            if any(
                rng.min_row <= row_idx <= rng.max_row
                and rng.min_col <= col_idx <= rng.max_col
                and rng.max_col > rng.min_col
                for rng in ws.merged_cells.ranges
            ):
                continue
            val = cell.value
            if val is None:
                continue
            text = str(val)
            if text.startswith("="):
                text = "123,456.78"
            longest_line = max((len(line) for line in text.splitlines()), default=0)
            max_len = max(max_len, longest_line)
        ws.column_dimensions[letter].width = max(min_width, min(max_len + 4, max_width))


def _apply_status_badge(cell, status_text: str, st: dict) -> None:
    low = status_text.lower()
    if any(k in low for k in ("pass", "oui", "complet", "100%", "valide")):
        cell.fill = st["ok_fill"]
        cell.font = st["ok_font"]
    elif any(k in low for k in ("partiel", "skipped", "attention", "manuel")):
        cell.fill = st["warn_fill"]
        cell.font = st["warn_font"]
    else:
        cell.fill = st["bad_fill"]
        cell.font = st["bad_font"]
    cell.alignment = st["align_center"]
    cell.border = st["border"]


def _build_overview_sheet(
    wb,
    territorial_doc: dict,
    exposure_doc: dict,
    quality_doc: dict,
    st: dict,
) -> None:
    ws = wb.active
    ws.title = "01_Vue_Ensemble"
    ws.views.sheetView[0].showGridLines = True

    meta = territorial_doc.get("metadata", {})
    row = _add_banner(
        ws,
        "TERRITORIAL PULSE — JEU DE DONNÉES CONSOLIDÉ (MAROC / TTA)",
        "Périmètre Data Engineering · Données réelles, traçables et contrôlées qualité (aucune donnée fictive)",
        9,
        st,
    )

    row = _add_section_title(ws, row, "1. Métadonnées du jeu de données", 9, st)
    meta_rows = [
        ("Région couverte", ", ".join(meta.get("region_scope", []))),
        ("Année de référence", meta.get("reference_year")),
        ("Version du contrat / dataset / pipeline", f"{meta.get('contract_version')} / {meta.get('dataset_version')} / {quality_doc.get('pipeline_version')}"),
        ("Nombre de territoires", meta.get("territory_count")),
        ("Données fictives (is_mock)", "NON (données publiques réelles traçables)" if not meta.get("is_mock") else "OUI"),
        ("Horodatage pipeline (territorial_data)", meta.get("generated_at")),
        ("Horodatage export Excel", datetime.now(timezone.utc).isoformat(timespec="seconds")),
    ]
    for idx, (k, v) in enumerate(meta_rows):
        c_k = ws.cell(row, 1, k)
        c_v = ws.cell(row, 2, v)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
        c_k.font = st["bold_font"]
        c_k.fill = st["zebra_fill"] if idx % 2 else st["white_fill"]
        c_k.border = st["border"]
        c_k.alignment = st["align_left"]
        c_v.font = st["body_font"]
        c_v.fill = st["zebra_fill"] if idx % 2 else st["white_fill"]
        c_v.border = st["border"]
        c_v.alignment = st["align_left"]
        ws.row_dimensions[row].height = 20
        row += 1

    row += 1
    row = _add_section_title(ws, row, "2. Synthèse chiffrée (calculée par formules Excel)", 9, st)
    row = _write_table_headers(ws, row, ["Indicateur de pilotage", "Valeur", "Unité / Détail"], st)
    kpi_start = row
    kpis = [
        ("Territoires présents", "=COUNTA('02_Donnees_Territoriales'!A2:A9)", "#,##0", "8 préfectures et provinces de TTA"),
        ("Cellules attendues (8 × 5 indicateurs)", "=COUNTA('02_Donnees_Territoriales'!A2:A9)*5", "#,##0", "Périmètre principal du contrat"),
        ("Cellules renseignées", "=COUNT('02_Donnees_Territoriales'!F2:J9)", "#,##0", "Valeurs non vides mesurées"),
        ("Taux de complétude global", f"=B{kpi_start + 2}/B{kpi_start + 1}", "0.0%", "Manquants = 7 cellules tourism_activity (non estimées)"),
        ("Population municipale totale (TTA, 2024)", "=SUM('02_Donnees_Territoriales'!G2:G9)", "#,##0", "Somme exacte = total régional HCP (4 008 655)"),
        ("Établissements à but lucratif (TTA, 2024)", "=SUM('02_Donnees_Territoriales'!H2:H9)", "#,##0", "Somme exacte = total régional HCP (124 653)"),
        ("Emploi permanent total (TTA, 2024)", "=SUM('03_Expositions_Crash_Test'!I6:I13)", "#,##0", "Somme exacte = total régional HCP CEE (501 547)"),
        ("Contrôles qualité automatiques réussis", "=COUNTIF('08_Controle_Qualite'!C6:C13,\"pass\")", "#,##0", "Sur 8 contrôles (C01 à C08)"),
    ]
    for idx, (label, formula, fmt, detail) in enumerate(kpis):
        c1 = ws.cell(row, 1, label)
        c2 = ws.cell(row, 2, formula)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
        c3 = ws.cell(row, 3, detail)
        _style_data_cell(c1, label, st, idx % 2 == 1)
        c1.font = st["bold_font"]
        _style_data_cell(c2, formula, st, idx % 2 == 1, fmt)
        c2.font = st["bold_font"]
        _style_data_cell(c3, detail, st, idx % 2 == 1)
        ws.row_dimensions[row].height = 20
        row += 1

    row += 1
    row = _add_section_title(ws, row, "3. Couverture par indicateur et consignes d'affichage", 9, st)
    headers = [
        "Clé", "Libellé", "Remplis", "Attendus", "Couverture",
        "Millésime(s)", "Partielle ?", "Afficher l'année ?", "Précautions d'interprétation",
    ]
    row = _write_table_headers(ws, row, headers, st)
    guidance = quality_doc.get("display_guidance", {})
    by_ind = quality_doc.get("coverage", {}).get("by_indicator", {})

    for idx, key in enumerate(config.INDICATOR_KEYS):
        cov = by_ind.get(key, {})
        g = guidance.get(key, {})
        years = ", ".join(str(y) for y in g.get("years_present", [])) or "—"
        notes = "\n• ".join(g.get("notes", []))
        if notes:
            notes = "• " + notes
        vals = [
            key,
            INDICATOR_META[key]["label"],
            cov.get("remplis"),
            cov.get("attendus"),
            cov.get("taux"),
            years,
            "Oui" if g.get("partial_coverage") else "Non",
            "Oui" if g.get("show_year_required") else "Non",
            notes,
        ]
        for c_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, c_idx, val)
            fmt = "#,##0" if c_idx in (3, 4) else ("0.0%" if c_idx == 5 else None)
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
            if c_idx == 5:
                taux = cov.get("taux", 0)
                if taux == 1.0:
                    _apply_status_badge(cell, "100%", st)
                elif taux > 0:
                    _apply_status_badge(cell, "partiel", st)
                else:
                    _apply_status_badge(cell, "vide", st)
                cell.number_format = "0.0%"
        ws.row_dimensions[row].height = max(24, 15 * max(1, notes.count("\n") + 1))
        row += 1

    row += 1
    row = _add_section_title(ws, row, "4. Règles non négociables appliquées à ce classeur", 9, st)
    rules = [
        "Règle 1 — Aucune valeur inventée : une cellule vide signifie « non mesuré » (jamais 0, jamais estimée).",
        "Règle 2 — Traçabilité complète : chaque valeur non nulle référence un source_id et un millésime dans l'onglet 07_Sources_et_Tracabilite.",
        "Règle 7 — Séparation strict mock/réel : aucune donnée de data/mock/ ne figure dans ce classeur.",
        "Règle 8 — Signaux indirects et définitions : chômage RGPH ≠ chômage EMO ; population municipale ≠ population légale ; VIIRS = densité moyenne de radiance (signal indirect 2023) ; tourisme = EHTC classés uniquement.",
    ]
    for r_txt in rules:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=9)
        cell = ws.cell(row, 1, r_txt)
        cell.font = st["muted_font"]
        cell.alignment = st["align_left"]
        ws.row_dimensions[row].height = 20
        row += 1

    _autofit_columns(ws, min_width=12, max_width=65)


def _build_territorial_sheet(wb, territorial_doc: dict, quality_doc: dict, st: dict) -> None:
    ws = wb.create_sheet("02_Donnees_Territoriales")
    headers = (
        ["territory_id", "region", "territory_name", "admin_code", "year"]
        + list(config.INDICATOR_KEYS)
        + [f"src_{k}" for k in config.INDICATOR_KEYS]
        + [f"yr_{k}" for k in config.INDICATOR_KEYS]
    )
    row = _write_table_headers(ws, 1, headers, st)

    records = sorted(
        territorial_doc.get("territories", []),
        key=lambda t: (t["territory_id"], t["year"]),
    )
    for idx, rec in enumerate(records):
        inds = rec.get("indicators", {})
        srcs = rec.get("sources", {})
        yrs = rec.get("indicator_years", {})
        vals = (
            [
                rec.get("territory_id"),
                rec.get("region"),
                rec.get("territory_name"),
                rec.get("admin_code"),
                rec.get("year"),
            ]
            + [inds.get(k) for k in config.INDICATOR_KEYS]
            + [srcs.get(k) for k in config.INDICATOR_KEYS]
            + [yrs.get(k) for k in config.INDICATOR_KEYS]
        )
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            fmt = None
            if 6 <= col_idx <= 10:
                key = config.INDICATOR_KEYS[col_idx - 6]
                fmt = INDICATOR_META[key]["num_fmt"]
            elif col_idx == 5 or col_idx >= 16:
                fmt = "0"
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
        ws.row_dimensions[row].height = 20
        row += 1

    # Ligne de synthèse régionale (formules + références officielles)
    last_data_row = row - 1
    summary_vals = [
        "TTA-REG",
        config.REGION_DISPLAY,
        "Synthèse régionale (calcul Excel / encadrement)",
        None,
        territorial_doc.get("metadata", {}).get("reference_year"),
        f"=AVERAGE(F2:F{last_data_row})",  # moyenne simple indicative; ref officielle ci-dessous
        f"=SUM(G2:G{last_data_row})",
        f"=SUM(H2:H{last_data_row})",
        f"=SUM(I2:I{last_data_row})",
        f"=AVERAGE(J2:J{last_data_row})",
    ] + [""] * 10
    for col_idx, val in enumerate(summary_vals, start=1):
        cell = ws.cell(row, col_idx, val if val != "" else None)
        cell.fill = st["total_fill"]
        cell.font = st["bold_font"]
        cell.border = st["border_total"]
        if 6 <= col_idx <= 10:
            key = config.INDICATOR_KEYS[col_idx - 6]
            cell.number_format = INDICATOR_META[key]["num_fmt"]
            cell.alignment = st["align_right"]
        elif col_idx == 5:
            cell.number_format = "0"
            cell.alignment = st["align_right"]
        else:
            cell.alignment = st["align_left"]
    ws.row_dimensions[row].height = 22
    row += 2

    # Note importante : taux officiel régional vs moyenne simple
    consistency = {c.get("indicator"): c for c in quality_doc.get("consistency_checks", [])}
    unemp_ref = consistency.get("unemployment_rate", {}).get("region_value_published")
    viirs_ref = consistency.get("night_lights", {}).get("region_value_published")
    viirs_note = (
        f" et {viirs_ref} nW/cm²/sr (radiance union VIIRS)"
        if viirs_ref is not None
        else " ; pour VIIRS (radiance moyenne, non additive), voir les moyennes pondérées par pixels dans 04_VIIRS_et_Ratios"
    )
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=12)
    note = ws.cell(
        row,
        1,
        f"Note : Les cellules grisées vides signifient « non mesuré » (jamais 0). "
        f"Pour les indicateurs non additifs, la valeur régionale officielle publiée est {unemp_ref}% (chômage RGPH pondéré)"
        f"{viirs_note}, à ne pas confondre avec une moyenne simple.",
    )
    note.font = st["muted_font"]
    note.alignment = st["align_left"]
    ws.row_dimensions[row].height = 28

    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:T{last_data_row}"
    _autofit_columns(ws, min_width=11, max_width=32)


def _build_exposure_sheet(wb, exposure_doc: dict, st: dict) -> None:
    ws = wb.create_sheet("03_Expositions_Crash_Test")
    row = _add_banner(
        ws,
        "EXPOSITIONS AUX CHOCS EXTÉRIEURS (CRASH-TEST GÉOPOLITIQUE)",
        exposure_doc.get("metadata", {}).get("avertissement", ""),
        11,
        st,
    )

    row = _add_section_title(ws, row, "1. Canal couvert au niveau provincial : Demande européenne (HCP-CEE-2024)", 11, st)
    headers = [
        "territory_id",
        "region",
        "territory_name",
        "year",
        "industrial_employment_share",
        "large_establishment_employment_share",
        "industrial_employment",
        "large_establishment_employment",
        "total_permanent_employment",
        "src_industrial_employment_share",
        "src_large_establishment_employment_share",
    ]
    header_row = row
    row = _write_table_headers(ws, row, headers, st)
    first_data_row = row

    territories = sorted(exposure_doc.get("territories", []), key=lambda t: t["territory_id"])
    for idx, rec in enumerate(territories):
        exp = rec.get("exposure", {})
        raw = rec.get("raw_counts", {})
        srcs = rec.get("sources", {})
        vals = [
            rec.get("territory_id"),
            rec.get("region"),
            rec.get("territory_name"),
            rec.get("year"),
            exp.get("industrial_employment_share"),
            exp.get("large_establishment_employment_share"),
            raw.get("industrial_employment"),
            raw.get("large_establishment_employment"),
            raw.get("total_permanent_employment"),
            srcs.get("industrial_employment_share"),
            srcs.get("large_establishment_employment_share"),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            fmt = None
            if col_idx in (5, 6):
                fmt = "0.00%"
            elif col_idx in (7, 8, 9):
                fmt = "#,##0"
            elif col_idx == 4:
                fmt = "0"
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
        ws.row_dimensions[row].height = 20
        row += 1

    last_data_row = row - 1
    totals = [
        "TTA-REG",
        config.REGION_DISPLAY,
        "Total / Part régionale (formules Excel)",
        exposure_doc.get("metadata", {}).get("reference_year"),
        f"=G{row}/I{row}",
        f"=H{row}/I{row}",
        f"=SUM(G{first_data_row}:G{last_data_row})",
        f"=SUM(H{first_data_row}:H{last_data_row})",
        f"=SUM(I{first_data_row}:I{last_data_row})",
        "HCP-CEE-2024",
        "HCP-CEE-2024",
    ]
    for col_idx, val in enumerate(totals, start=1):
        cell = ws.cell(row, col_idx, val)
        cell.fill = st["total_fill"]
        cell.font = st["bold_font"]
        cell.border = st["border_total"]
        if col_idx in (5, 6):
            cell.number_format = "0.00%"
            cell.alignment = st["align_right"]
        elif col_idx in (7, 8, 9):
            cell.number_format = "#,##0"
            cell.alignment = st["align_right"]
        elif col_idx == 4:
            cell.number_format = "0"
            cell.alignment = st["align_right"]
        else:
            cell.alignment = st["align_left"]
    ws.row_dimensions[row].height = 22
    row += 2

    row = _add_section_title(ws, row, "2. Inventaire des 6 canaux du crash-test géopolitique", 11, st)
    ch_headers = ["Canal", "Libellé", "Couvert ?", "Indicateurs / Source", "Justification / Limites"]
    row = _write_table_headers(ws, row, ch_headers, st)
    for idx, (ch_key, info) in enumerate(exposure_doc.get("channels", {}).items()):
        couvert = bool(info.get("couvert"))
        detail_src = (
            f"{', '.join(info.get('indicateurs', []))} ({info.get('source_id')})"
            if couvert
            else "—"
        )
        reason = info.get("note") if couvert else info.get("raison", "")
        vals = [ch_key, info.get("libelle"), "Oui" if couvert else "Non", detail_src, reason]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            _style_data_cell(cell, val, st, idx % 2 == 1)
            if col_idx == 3:
                _apply_status_badge(cell, "Oui" if couvert else "Non", st)
        ws.merge_cells(start_row=row, start_column=5, end_row=row, end_column=11)
        ws.row_dimensions[row].height = 30
        row += 1

    ws.freeze_panes = f"D{first_data_row}"
    ws.auto_filter.ref = f"A{header_row}:K{last_data_row}"
    _autofit_columns(ws, min_width=12, max_width=45)


def _build_viirs_ratios_sheet(
    wb,
    territorial_doc: dict,
    provenance_records: list[dict[str, Any]],
    geo_ref: dict[str, dict[str, Any]],
    st: dict,
) -> None:
    ws = wb.create_sheet("04_VIIRS_et_Ratios")
    row = _add_banner(
        ws,
        "DÉTAILS VIIRS GEE (PIXELS) & RATIOS TERRITORIAUX DÉRIVÉS",
        "Les ratios ci-dessous sont calculés dynamiquement par formules Excel à partir des données officielles et des pixels GEE.",
        11,
        st,
    )

    viirs_stats: dict[str, dict[str, Any]] = {}
    for prov in provenance_records:
        if prov.get("source_id") == "VIIRS-GEE-V22":
            viirs_stats = prov.get("statistiques_par_territoire", {})
            break

    row = _add_section_title(ws, row, "1. Radiance zonale (moyenne vs masse lumineuse totale) et densité économique", 11, st)
    headers = [
        "territory_id",
        "territory_name",
        "iso_3166_2",
        "surface_km2",
        "pixels_viirs",
        "radiance_moyenne_nw",
        "masse_lumineuse_totale_proxy",
        "population_2024",
        "densite_pop_hab_km2",
        "etablissements_pour_10k_hab",
        "radiance_totale_pour_10k_hab",
    ]
    row = _write_table_headers(ws, row, headers, st)
    first_data_row = row

    territories = sorted(territorial_doc.get("territories", []), key=lambda t: t["territory_id"])
    for idx, t in enumerate(territories):
        tid = t["territory_id"]
        t_row_in_main = idx + 2  # correspondance directe ligne par ligne avec 02_Donnees_Territoriales
        geo = geo_ref.get(tid, {})
        vstat = viirs_stats.get(tid, {})
        vals = [
            tid,
            t.get("territory_name"),
            geo.get("iso_3166_2"),
            geo.get("area_km2"),
            vstat.get("pixels"),
            f"='02_Donnees_Territoriales'!J{t_row_in_main}",
            f"=E{row}*F{row}",
            f"='02_Donnees_Territoriales'!G{t_row_in_main}",
            f"=IF(D{row}>0,H{row}/D{row},\"\")",
            f"='02_Donnees_Territoriales'!H{t_row_in_main}/H{row}*10000",
            f"=G{row}/H{row}*10000",
        ]
        fmts = [None, None, None, "#,##0", "#,##0", "0.0000", "#,##0.0", "#,##0", "#,##0.0", "0.0", "0.0"]
        for col_idx, (val, fmt) in enumerate(zip(vals, fmts), start=1):
            cell = ws.cell(row, col_idx, val)
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
        ws.row_dimensions[row].height = 20
        row += 1

    last_data_row = row - 1
    totals = [
        "TTA-REG",
        "Total / Moyenne pondérée régionale",
        "MA-01",
        f"=SUM(D{first_data_row}:D{last_data_row})",
        f"=SUM(E{first_data_row}:E{last_data_row})",
        f"=G{row}/E{row}",
        f"=SUM(G{first_data_row}:G{last_data_row})",
        f"=SUM(H{first_data_row}:H{last_data_row})",
        f"=H{row}/D{row}",
        f"=SUM('02_Donnees_Territoriales'!H2:H9)/H{row}*10000",
        f"=G{row}/H{row}*10000",
    ]
    fmts_total = [None, None, None, "#,##0", "#,##0", "0.0000", "#,##0.0", "#,##0", "#,##0.0", "0.0", "0.0"]
    for col_idx, (val, fmt) in enumerate(zip(totals, fmts_total), start=1):
        cell = ws.cell(row, col_idx, val)
        cell.fill = st["total_fill"]
        cell.font = st["bold_font"]
        cell.border = st["border_total"]
        if fmt:
            cell.number_format = fmt
            cell.alignment = st["align_right"]
        else:
            cell.alignment = st["align_left"]
    ws.row_dimensions[row].height = 22
    row += 2

    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=11)
    note = ws.cell(
        row,
        1,
        "Note méthodologique (data_quality_report.json) : La radiance moyenne VIIRS mesure une densité d'éclairage (corrélation +0,45 avec la population). "
        "Le produit « radiance_moyenne × pixels » approxime la masse lumineuse totale (corrélation +0,88 avec la population). "
        "Surfaces issues des limites de référence OSM (backend/reference/geo/tta_provinces.geojson).",
    )
    note.font = st["muted_font"]
    note.alignment = st["align_left"]
    ws.row_dimensions[row].height = 30

    ws.freeze_panes = f"C{first_data_row}"
    _autofit_columns(ws, min_width=12, max_width=32)


def _build_territory_ref_sheet(wb, territorial_doc: dict, geo_ref: dict[str, dict[str, Any]], st: dict) -> None:
    ws = wb.create_sheet("05_Referentiel_Territoires")
    headers = [
        "territory_id",
        "territory_name",
        "type_administratif",
        "region",
        "hcp_label",
        "iso_3166_2",
        "admin_code_dans_dataset",
        "surface_km2_osm",
        "nom_officiel_osm_ar_tf",
    ]
    row = _write_table_headers(ws, 1, headers, st)

    by_id = {t["territory_id"]: t for t in territorial_doc.get("territories", [])}
    for idx, t in enumerate(config.TERRITORIES):
        tid = t["territory_id"]
        geo = geo_ref.get(tid, {})
        rec = by_id.get(tid, {})
        src_name = geo.get("source_name", "")
        t_type = "Préfecture" if "Préfecture" in src_name or tid in ("TNG-01", "TNG-02") else "Province"
        vals = [
            tid,
            t["territory_name"],
            t_type,
            config.REGION_DISPLAY,
            t["hcp_label"],
            geo.get("iso_3166_2"),
            rec.get("admin_code"),
            geo.get("area_km2"),
            src_name,
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            fmt = "#,##0" if col_idx == 8 else None
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
        ws.row_dimensions[row].height = 22
        row += 1

    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:I{row - 1}"
    _autofit_columns(ws, min_width=14, max_width=45)


def _build_dictionary_sheet(wb, quality_doc: dict, st: dict) -> None:
    ws = wb.create_sheet("06_Dictionnaire_Donnees")
    headers = [
        "Champ", "Onglet", "Libellé", "Type", "Unité",
        "Domaine valide", "Couverture actuelle", "Règle / Précautions d'interprétation",
    ]
    row = _write_table_headers(ws, 1, headers, st)

    by_ind = quality_doc.get("coverage", {}).get("by_indicator", {})
    guidance = quality_doc.get("display_guidance", {})

    rows_def = [
        ("territory_id", "02 / 03 / 04", "Identifiant stable du territoire", "string", "—", "TNG-01 … TNG-08", "8/8", "Clé primaire immuable."),
        ("region", "02 / 03", "Nom de la région", "string", "—", "Tanger-Tétouan-Al Hoceïma", "8/8", "Périmètre MVP unique."),
        ("territory_name", "02 / 03 / 04", "Nom d'affichage (préfecture/province)", "string", "—", "8 territoires", "8/8", "Normalisé (avec tréma sur Al Hoceïma)."),
        ("admin_code", "02", "Code administratif officiel", "string | null", "—", "—", "0/8", "Laissé vide (portail RGPH identifie par chemin textuel)."),
        ("year", "02 / 03", "Année de référence du tableau", "int", "année", "2024", "8/8", "Peut différer du millésime d'un indicateur (voir yr_*)."),
    ]
    for key in config.INDICATOR_KEYS:
        m = INDICATOR_META[key]
        cov = by_ind.get(key, {})
        notes = " | ".join(guidance.get(key, {}).get("notes", []))
        rows_def.append((
            key,
            "02_Donnees_Territoriales",
            m["label"],
            m["type"],
            m["unit"],
            m["domain"],
            f"{cov.get('remplis', 0)}/{cov.get('attendus', 8)}",
            notes,
        ))
        rows_def.append((f"src_{key}", "02_Donnees_Territoriales", f"Source de {key}", "string | null", "—", "source_id du catalogue", "Si valeur ≠ vide", "Obligatoire dès que l'indicateur est non nul (Règle 2)."))
        rows_def.append((f"yr_{key}", "02_Donnees_Territoriales", f"Millésime réel de {key}", "int | null", "année", "2019–2024", "Si valeur ≠ vide", "Indique l'année réelle de la mesure (ex. VIIRS = 2023)."))

    rows_def.extend([
        ("industrial_employment_share", "03_Expositions_Crash_Test", "Part de l'emploi permanent dans l'industrie", "float", "ratio [0-1]", "0.0 – 1.0", "8/8", "Proxy de dépendance à la demande européenne (HCP-CEE-2024)."),
        ("large_establishment_employment_share", "03_Expositions_Crash_Test", "Part de l'emploi en établissements 200+ salariés", "float", "ratio [0-1]", "0.0 – 1.0", "8/8", "0.0 = valeur mesurée réelle (aucun établissement 200+ dans 3 provinces)."),
        ("industrial_employment", "03_Expositions_Crash_Test", "Emploi permanent industriel", "int", "emplois", ">= 0", "8/8", "Brut issu du tableau secteur (dataset 85)."),
        ("large_establishment_employment", "03_Expositions_Crash_Test", "Emploi permanent en établissements 200+", "int", "emplois", ">= 0", "8/8", "Brut issu du tableau taille (dataset 87)."),
        ("total_permanent_employment", "03_Expositions_Crash_Test", "Emploi permanent total (but lucratif)", "int", "emplois", "> 0", "8/8", "Somme des 8 provinces = 501 547 (exact total régional)."),
        ("pixels_viirs", "04_VIIRS_et_Ratios", "Nombre de pixels VIIRS par polygone", "int", "pixels", "> 0", "8/8", "Pixels à ~463,83 m dans le polygone geoBoundaries ADM2."),
        ("masse_lumineuse_totale_proxy", "04_VIIRS_et_Ratios", "Radiance moyenne × pixels", "float", "proxy cumulé", ">= 0", "8/8", "Formule Excel ; corrèle à +0,88 avec la population."),
    ])

    for idx, r_vals in enumerate(rows_def):
        for col_idx, val in enumerate(r_vals, start=1):
            cell = ws.cell(row, col_idx, val)
            _style_data_cell(cell, val, st, idx % 2 == 1)
        ws.row_dimensions[row].height = max(20, 14 * max(1, len(str(r_vals[-1])) // 55 + 1))
        row += 1

    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:H{row - 1}"
    _autofit_columns(ws, min_width=12, max_width=58)


def _build_sources_sheet(
    wb,
    sources_doc: dict,
    provenance_records: list[dict[str, Any]],
    st: dict,
) -> None:
    ws = wb.create_sheet("07_Sources_et_Tracabilite")
    row = _add_banner(
        ws,
        "CATALOGUE DES SOURCES ET JOURNAL DE PROVENANCE (RÈGLE 2)",
        f"Généré le {sources_doc.get('generated_at', '')}",
        9,
        st,
    )

    row = _add_section_title(ws, row, "1. Catalogue officiel des sources déclarées (sources_catalog.json)", 9, st)
    cat_headers = [
        "source_id", "Organisme", "Produit", "Indicateurs",
        "Période", "Niveau géo", "Licence", "Fichier brut local", "Note / Limites",
    ]
    row = _write_table_headers(ws, row, cat_headers, st)

    for idx, (sid, info) in enumerate(sources_doc.get("sources", {}).items()):
        vals = [
            sid,
            info.get("organisme"),
            info.get("produit"),
            ", ".join(info.get("indicateurs", [])),
            info.get("periode_couverte"),
            info.get("niveau_geographique"),
            info.get("licence"),
            info.get("fichier_origine") or "—",
            info.get("note"),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            _style_data_cell(cell, val, st, idx % 2 == 1)
        ws.row_dimensions[row].height = max(24, 15 * max(1, len(str(info.get("note") or "")) // 50 + 1))
        row += 1

    row += 1
    row = _add_section_title(ws, row, "2. Fiches de provenance brutes (data/raw/*.provenance.json)", 9, st)
    prov_headers = [
        "Fiche provenance", "source_id", "Fichier brut", "Date",
        "Méthode / Plateforme", "Taille (octets)", "SHA-256", "SHA-256 canonique", "URL / Détails",
    ]
    row = _write_table_headers(ws, row, prov_headers, st)

    for idx, p in enumerate(provenance_records):
        methode = p.get("methode_acces") or p.get("plateforme") or p.get("methode") or ""
        date_val = p.get("date_telechargement") or p.get("date_extraction") or p.get("date_saisie") or ""
        url_detail = p.get("url") or p.get("jeu") or p.get("organisme") or ""
        vals = [
            p.get("_provenance_file"),
            p.get("source_id"),
            p.get("fichier"),
            date_val,
            methode,
            p.get("taille_octets"),
            p.get("sha256"),
            p.get("sha256_canonique"),
            url_detail,
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            fmt = "#,##0" if col_idx == 6 and val is not None else None
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
        ws.row_dimensions[row].height = 24
        row += 1

    ws.freeze_panes = "B5"
    _autofit_columns(ws, min_width=12, max_width=52)


def _build_quality_sheet(wb, quality_doc: dict, exposure_doc: dict, st: dict) -> None:
    ws = wb.create_sheet("08_Controle_Qualite")
    row = _add_banner(
        ws,
        "RAPPORT DE CONTRÔLE QUALITÉ AUTOMATIQUE (C01–C08) & LACUNES",
        f"Généré le {quality_doc.get('generated_at', '')} · Contrat v{quality_doc.get('contract_version', '')}",
        6,
        st,
    )

    row = _add_section_title(ws, row, "1. Contrôles automatiques de conformité", 6, st)
    row = _write_table_headers(ws, row, ["Code", "Vérification", "Statut"], st)
    for idx, chk in enumerate(quality_doc.get("checks", [])):
        vals = [chk.get("id"), chk.get("description"), chk.get("status")]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            _style_data_cell(cell, val, st, idx % 2 == 1)
            if col_idx == 3:
                _apply_status_badge(cell, str(val), st)
        ws.row_dimensions[row].height = 20
        row += 1

    row += 1
    row = _add_section_title(ws, row, "2. Contrôles de cohérence régionale (sommes & encadrements)", 6, st)
    row = _write_table_headers(
        ws,
        row,
        ["Indicateur", "Type", "Somme / Min–Max provinces", "Valeur régionale publiée", "Statut", "Commentaire"],
        st,
    )
    cons_list = list(quality_doc.get("consistency_checks", []))
    exp_cons = exposure_doc.get("consistency_check")
    if exp_cons:
        cons_list.append({
            "indicator": exp_cons.get("indicator"),
            "type": "somme (exposure_data)",
            "sum_of_provinces": round(float(exp_cons.get("sum_of_provinces", 0)), 2),
            "region_value_published": exp_cons.get("region_value_published"),
            "status": exp_cons.get("status"),
            "comment": "Somme de l'emploi permanent des 8 provinces = total régional CEE.",
        })

    for idx, c in enumerate(cons_list):
        if "sum_of_provinces" in c:
            prov_summary = c["sum_of_provinces"]
        elif "province_min" in c and "province_max" in c:
            prov_summary = f"[{c['province_min']} ; {c['province_max']}]"
        else:
            prov_summary = "—"
        vals = [
            c.get("indicator"),
            c.get("type"),
            prov_summary,
            c.get("region_value_published"),
            c.get("status"),
            c.get("comment"),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            fmt = "#,##0.####" if isinstance(val, (int, float)) else None
            _style_data_cell(cell, val, st, idx % 2 == 1, fmt)
            if col_idx == 5:
                _apply_status_badge(cell, str(val), st)
        ws.row_dimensions[row].height = 24
        row += 1

    row += 1
    row = _add_section_title(ws, row, "3. Registre des cellules manquantes (jamais estimées)", 6, st)
    row = _write_table_headers(
        ws,
        row,
        ["territory_id", "territory_name", "Indicateur", "Sources consultées", "Action", "Raison documentée"],
        st,
    )
    for idx, m in enumerate(quality_doc.get("missing", [])):
        vals = [
            m.get("territory_id"),
            m.get("territory_name"),
            m.get("indicator"),
            ", ".join(m.get("sources_searched", [])),
            m.get("action"),
            m.get("reason"),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row, col_idx, val)
            _style_data_cell(cell, val, st, idx % 2 == 1)
        ws.row_dimensions[row].height = 36
        row += 1

    _autofit_columns(ws, min_width=12, max_width=60)


def generate_workbook(output_path: Path = DEFAULT_OUTPUT) -> Path:
    """Construit le classeur Excel consolidé et retourne son chemin."""
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise ImportError(
            "openpyxl est requis pour exporter le classeur Excel "
            "(pip install -r data_pipeline/requirements.txt)."
        ) from exc

    territorial_doc = _load_json(config.PROCESSED_DIR / "territorial_data.json")
    exposure_doc = _load_json(config.PROCESSED_DIR / "exposure_data.json")
    quality_doc = _load_json(config.PROCESSED_DIR / "data_quality_report.json")
    sources_doc = _load_json(config.PROCESSED_DIR / "sources_catalog.json")
    provenance_records = _load_provenance_files()
    geo_ref = _load_geo_reference()

    wb = Workbook()
    st = _styles()

    _build_overview_sheet(wb, territorial_doc, exposure_doc, quality_doc, st)
    _build_territorial_sheet(wb, territorial_doc, quality_doc, st)
    _build_exposure_sheet(wb, exposure_doc, st)
    _build_viirs_ratios_sheet(wb, territorial_doc, provenance_records, geo_ref, st)
    _build_territory_ref_sheet(wb, territorial_doc, geo_ref, st)
    _build_dictionary_sheet(wb, quality_doc, st)
    _build_sources_sheet(wb, sources_doc, provenance_records, st)
    _build_quality_sheet(wb, quality_doc, exposure_doc, st)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genere le jeu de donnees consolide au format Excel (.xlsx)."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Chemin de sortie du classeur .xlsx (defaut : {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    print("=" * 72)
    print("EXPORT EXCEL — jeu de donnees consolide")
    print("=" * 72)
    out = generate_workbook(args.output)
    try:
        rel = out.relative_to(config.ROOT)
    except ValueError:
        rel = out
    print(f"  ecrit : {rel} ({out.stat().st_size:,} octets)".replace(",", " "))
    return 0


if __name__ == "__main__":
    sys.exit(main())
