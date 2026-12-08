"""Accès aux données territoriales (contrat A — Personne 1).

Ce service lit, valide et organise les enregistrements. Il ne calcule aucun
indicateur, ne comble aucune valeur manquante et ne modifie aucun champ.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from api.schemas.responses import RegionItem, SourceStatus, TerritorySummary
from api.schemas.territory import TerritorialRecord
from core.config import get_settings
from core.errors import InvalidDataFileError, TerritoryNotFoundError, YearNotAvailableError
from services.json_source import JsonSource, Loaded


@dataclass(frozen=True)
class TerritorialDataset:
    """Enregistrements validés, indexés par territoire et triés par année croissante."""

    by_territory: dict[str, list[TerritorialRecord]]

    @property
    def years(self) -> list[int]:
        return sorted({r.year for history in self.by_territory.values() for r in history})

    @property
    def latest_year(self) -> int | None:
        years = self.years
        return years[-1] if years else None


def parse_records(items: list[Any]) -> TerritorialDataset:
    """Valide chaque enregistrement contre le contrat A et refuse les doublons (territory_id, year)."""
    errors: list[dict[str, Any]] = []
    by_territory: dict[str, list[TerritorialRecord]] = defaultdict(list)
    seen: set[tuple[str, int]] = set()
    duplicates: list[str] = []

    for index, item in enumerate(items):
        try:
            record = TerritorialRecord.model_validate(item)
        except ValidationError as exc:
            errors.append({"index": index, "errors": exc.errors(include_url=False, include_context=False)})
            continue
        key = (record.territory_id, record.year)
        if key in seen:
            duplicates.append(f"{record.territory_id}/{record.year}")
            continue
        seen.add(key)
        by_territory[record.territory_id].append(record)

    if errors:
        raise InvalidDataFileError(
            "Des enregistrements ne respectent pas le contrat des données territoriales.",
            {"invalid_records": errors[:10], "invalid_count": len(errors)},
        )
    if duplicates:
        raise InvalidDataFileError(
            "Doublons (territory_id, year) détectés : le backend refuse de choisir arbitrairement.",
            {"duplicates": duplicates},
        )

    return TerritorialDataset(
        by_territory={tid: sorted(h, key=lambda r: r.year) for tid, h in by_territory.items()}
    )


class DataService:
    """Point d'accès unique aux données territoriales."""

    def __init__(self, path: Path) -> None:
        # Clé de la liste : « territories » (contrat de données v0.3.0, §3.1).
        self._source: JsonSource[TerritorialDataset] = JsonSource(path, "territories", parse_records)

    # ------------------------------------------------------------------ chargement

    def loaded(self) -> Loaded[TerritorialDataset]:
        return self._source.load()

    def dataset(self) -> TerritorialDataset:
        return self._source.load().content

    def status(self) -> SourceStatus:
        return self._source.status()

    # ------------------------------------------------------------------ requêtes

    def latest_year(self) -> int | None:
        return self.dataset().latest_year

    def regions(self) -> list[RegionItem]:
        counts: dict[str, int] = defaultdict(int)
        for history in self.dataset().by_territory.values():
            counts[history[-1].region] += 1
        return [RegionItem(region=name, territory_count=n) for name, n in sorted(counts.items())]

    def territories(self, region: str | None = None, year: int | None = None) -> list[TerritorySummary]:
        """Liste des territoires, filtrable par région et par année disponible."""
        items: list[TerritorySummary] = []
        for tid, history in self.dataset().by_territory.items():
            latest = history[-1]
            years = [r.year for r in history]
            if region is not None and latest.region != region:
                continue
            if year is not None and year not in years:
                continue
            items.append(
                TerritorySummary(
                    territory_id=tid,
                    region=latest.region,
                    territory_name=latest.territory_name,
                    years_available=years,
                    latest_year=latest.year,
                )
            )
        return sorted(items, key=lambda t: (t.region, t.territory_name))

    def history(self, territory_id: str) -> list[TerritorialRecord]:
        """Tous les enregistrements d'un territoire, par année croissante."""
        history = self.dataset().by_territory.get(territory_id)
        if not history:
            raise TerritoryNotFoundError(
                f"Territoire inconnu : {territory_id}.", {"territory_id": territory_id}
            )
        return history

    def record(self, territory_id: str, year: int | None = None) -> TerritorialRecord:
        """Enregistrement d'un territoire pour une année (la plus récente si `year` est absent)."""
        history = self.history(territory_id)
        if year is None:
            return history[-1]
        for record in history:
            if record.year == year:
                return record
        raise YearNotAvailableError(
            f"Aucune donnée pour {territory_id} en {year}.",
            {"territory_id": territory_id, "year": year, "years_available": [r.year for r in history]},
        )

    def panel(self, year: int | None = None, region: str | None = None) -> list[TerritorialRecord]:
        """Enregistrements de tous les territoires pour une année donnée (par défaut la plus récente).

        Un territoire sans donnée pour cette année n'est pas dans le panel : on ne
        reporte jamais la valeur d'une autre année à sa place.
        """
        dataset = self.dataset()
        target = year if year is not None else dataset.latest_year
        panel = [
            r
            for history in dataset.by_territory.values()
            for r in history
            if r.year == target and (region is None or r.region == region)
        ]
        return sorted(panel, key=lambda r: r.territory_id)


@lru_cache(maxsize=1)
def get_data_service() -> DataService:
    return DataService(get_settings().territorial_data_path)
