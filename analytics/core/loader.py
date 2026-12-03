"""Load and validate a territorial panel (Person 1's dataset or the mock one)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from analytics.core.indicators import COLUMN_ALIASES, INDICATORS, KEY_COLUMNS


class PanelError(ValueError):
    pass


def prepare_panel(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Harmonise columns and types. Returns (panel, warnings).

    Accepts monthly data (``date``) or yearly data (``year`` → January 1st).
    Unknown indicator columns are kept untouched; missing ones are reported,
    never silently invented.
    """
    warnings: list[str] = []
    ren = {k: v for k, v in COLUMN_ALIASES.items() if k in df.columns and v not in df.columns}
    for pre in ("src_", "yr_"):  # source and vintage columns follow their indicator
        ren |= {pre + k: pre + v for k, v in COLUMN_ALIASES.items() if pre + k in df.columns and pre + v not in df.columns}
    df = df.rename(columns=ren)
    if "date" not in df.columns and "year" in df.columns:
        df = df.assign(date=pd.to_datetime(df["year"].astype(int).astype(str) + "-01-01"))
        warnings.append("Données annuelles : désaisonnalisation et tendances mensuelles désactivées.")
    if "territory_name" not in df.columns and "territory_id" in df.columns:
        df = df.assign(territory_name=df["territory_id"])
    if "region" not in df.columns:
        df = df.assign(region="")
    missing_keys = [c for c in KEY_COLUMNS if c not in df.columns]
    if missing_keys:
        raise PanelError(f"Colonnes clés manquantes : {missing_keys}")

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.to_period("M").dt.to_timestamp()
    df["territory_id"] = df["territory_id"].astype(str)
    for key in INDICATORS:
        if key in df.columns:
            df[key] = pd.to_numeric(df[key], errors="coerce")
        else:
            warnings.append(f"Indicateur absent du dataset : {key} (composante ignorée ou partielle).")
    if "population" not in df.columns:
        warnings.append("Population absente : les indicateurs par habitant sont utilisés en valeur brute.")
    dupes = df.duplicated(["territory_id", "date"]).sum()
    if dupes:
        warnings.append(f"{dupes} doublons territoire×date : moyenne appliquée.")
        num = df.select_dtypes("number").columns
        first = df.groupby(["territory_id", "date"], as_index=False).first()
        means = df.groupby(["territory_id", "date"], as_index=False)[list(num)].mean()
        df = first.drop(columns=list(num)).merge(means, on=["territory_id", "date"])
    if "is_synthetic" not in df.columns:
        df["is_synthetic"] = False
    df = df.sort_values(["territory_id", "date"]).reset_index(drop=True)
    return df, warnings


def load_panel(path: str | Path) -> tuple[pd.DataFrame, list[str]]:
    path = Path(path)
    if path.suffix == ".json":
        doc = json.loads(path.read_text(encoding="utf-8"))
        meta = {}
        if isinstance(doc, dict) and "territories" in doc:  # P1 contract: {"metadata": ..., "territories": [...]}
            meta, doc = doc.get("metadata", {}), doc["territories"]
        rows = []
        for t in doc:
            row = {k: v for k, v in t.items() if not isinstance(v, dict)}
            row |= t.get("indicators", {})
            row |= {f"src_{k}": v for k, v in (t.get("sources") or {}).items()}
            row |= {f"yr_{k}": v for k, v in (t.get("indicator_years") or {}).items()}
            rows.append(row)
        raw = pd.DataFrame(rows)
        if "is_mock" in meta:
            raw["is_synthetic"] = bool(meta["is_mock"])
    elif path.suffix == ".parquet":
        raw = pd.read_parquet(path)
    else:
        raw = pd.read_csv(path)
    return prepare_panel(raw)


def source_info(panel: pd.DataFrame) -> dict:
    """Source identifier and vintage (year) of each indicator, when the dataset provides them."""
    out = {}
    for key in INDICATORS:
        if key not in panel.columns or not panel[key].notna().any():
            continue
        info = {}
        for pre, name in (("src_", "sources"), ("yr_", "years")):
            col = pre + key
            if col in panel.columns:
                vals = panel.loc[panel[key].notna(), col].dropna().unique().tolist()
                info[name] = sorted(int(v) if name == "years" else str(v) for v in vals)
        out[key] = info
    return out
