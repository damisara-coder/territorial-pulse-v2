from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import pytest

from core.config import DEFAULT_ANALYTICS_RESULTS_PATH, DEFAULT_TERRITORIAL_DATA_PATH, REPO_ROOT

FIXTURE_TERRITORIAL = REPO_ROOT / DEFAULT_TERRITORIAL_DATA_PATH
FIXTURE_ANALYTICS = REPO_ROOT / DEFAULT_ANALYTICS_RESULTS_PATH


def record(tid: str = "T-01", year: int = 2024, **overrides: Any) -> dict[str, Any]:
    base = {
        "territory_id": tid,
        "region": "Région test",
        "territory_name": f"Territoire {tid}",
        "year": year,
        "admin_code": None,
        "indicators": {"population": 1000, "unemployment_rate": None},
        "sources": {"population": "MOCK", "unemployment_rate": None},
        "indicator_years": {"population": year, "unemployment_rate": None},
    }
    base.update(overrides)
    return base


@pytest.fixture
def write_json(tmp_path: Path) -> Callable[[str, Any], Path]:
    """Écrit un JSON temporaire HORS de backend/fixtures et de data/mock."""

    def _write(name: str, payload: Any) -> Path:
        path = tmp_path / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return path

    return _write
