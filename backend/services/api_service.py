"""Assemblage des réponses de l'API.

Ce service combine les données territoriales (Personne 1) et les résultats
Analytics (Personne 2) pour produire les réponses décrites dans
backend/docs/api_endpoints.md. Il ne fait AUCUN calcul statistique :

- les indicateurs et sources sont copiés tels quels ;
- les résultats Analytics sont copiés tels quels ;
- le seul traitement est un tri décroissant du pulse_score fourni
  (méthode `pulse_score_order`), avec rang de compétition en cas d'égalité
  (1, 2, 2, 4), pour ne pas départager arbitrairement deux territoires.

Les routes FastAPI ne font qu'appeler ces méthodes : toute la logique est
testable sans serveur HTTP.
"""

from __future__ import annotations

from functools import lru_cache

from api.schemas.analytics import AnalyticsResult
from api.schemas.responses import (
    CompareItem,
    CompareResponse,
    DashboardResponse,
    HealthResponse,
    IndicatorsResponse,
    Meta,
    RankInfo,
    RankingItem,
    RankingResponse,
    RecommendationsListResponse,
    RecommendationsResponse,
    RegionsResponse,
    TerritoriesResponse,
    TerritoryRecommendations,
    TerritoryRef,
)
from api.schemas.territory import TerritorialRecord
from core.errors import InvalidParameterError, TerritoryNotFoundError, YearNotAvailableError
from services.analytics_service import AnalyticsService, get_analytics_service
from services.data_checks import check_records
from services.data_service import DataService, get_data_service

COMPARE_MIN = 2
COMPARE_MAX = 5


def _ref(record: TerritorialRecord, with_year: bool = True) -> TerritoryRef:
    return TerritoryRef(
        territory_id=record.territory_id,
        region=record.region,
        territory_name=record.territory_name,
        admin_code=record.admin_code,
        year=record.year if with_year else None,
    )


def _period(years: list[int]) -> str | None:
    if not years:
        return None
    return str(years[0]) if years[0] == years[-1] else f"{years[0]}–{years[-1]}"


class ApiService:
    def __init__(self, data: DataService, analytics: AnalyticsService) -> None:
        self.data = data
        self.analytics = analytics

    # ------------------------------------------------------------------ utilitaires

    def _analytics_year(self) -> int | None:
        """Année à laquelle se rapportent les résultats Analytics.

        Le contrat B ne contient pas d'année (proposition A5 en attente) : on considère
        que les résultats portent sur la dernière année des données territoriales.
        """
        return self.data.latest_year()

    def _analytics_for(self, record: TerritorialRecord) -> AnalyticsResult | None:
        if record.year != self._analytics_year():
            return None
        return self.analytics.result_for(record.territory_id)

    def _meta(self, period: str | None, panel_year: int | None = None) -> Meta:
        return Meta(
            territorial_data=self.data.status(),
            analytics=self.analytics.status(),
            period=period,
            panel_size=len(self.data.panel(panel_year)),
        )

    def _ranked(
        self, year: int | None = None, region: str | None = None
    ) -> tuple[list[RankingItem], list[TerritoryRef]]:
        """Tri décroissant du pulse_score fourni. Les territoires sans score vont dans `unranked`."""
        target = year if year is not None else self.data.latest_year()
        panel = self.data.panel(target, region)
        results = self.analytics.results_or_empty() if target == self._analytics_year() else {}

        scored: list[tuple[float, TerritorialRecord, AnalyticsResult]] = []
        unranked: list[TerritoryRef] = []
        for record in panel:
            result = results.get(record.territory_id)
            if result is None or result.pulse_score is None:
                unranked.append(_ref(record))
            else:
                scored.append((result.pulse_score, record, result))

        scored.sort(key=lambda item: (-item[0], item[1].territory_name))
        items: list[RankingItem] = []
        for index, (score, record, result) in enumerate(scored):
            previous = items[-1] if items else None
            position = previous.position if previous and previous.pulse_score == score else index + 1
            items.append(
                RankingItem(
                    position=position,
                    territory_id=record.territory_id,
                    territory_name=record.territory_name,
                    region=record.region,
                    pulse_score=score,
                    trend=result.trend,
                )
            )
        return items, unranked

    # ------------------------------------------------------------------ endpoints

    def health(self) -> HealthResponse:
        data_status = self.data.status()
        analytics_status = self.analytics.status()
        issues: list[str] = []

        if not data_status.available:
            issues.append(f"Données territoriales indisponibles ({data_status.error}).")
        if not analytics_status.available:
            issues.append(f"Résultats Analytics indisponibles ({analytics_status.error}).")

        if data_status.available:
            records = [r for history in self.data.dataset().by_territory.values() for r in history]
            issues.extend(check_records(records))

        if data_status.available and analytics_status.available:
            panel_ids = {r.territory_id for r in self.data.panel()}
            result_ids = set(self.analytics.results_or_empty())
            if unknown := sorted(result_ids - panel_ids):
                issues.append(f"Résultats Analytics pour des territoires absents des données : {', '.join(unknown)}.")
            if missing := sorted(panel_ids - result_ids):
                issues.append(f"Territoires sans résultat Analytics : {', '.join(missing)}.")
        for label, status in (("territoriales", data_status), ("Analytics", analytics_status)):
            if status.available and status.nature == "undeclared":
                issues.append(f"Données {label} sans « is_mock » déclaré : traitées comme non vérifiées.")

        return HealthResponse(
            status="ok" if not issues else "degraded",
            territorial_data=data_status,
            analytics=analytics_status,
            issues=issues,
        )

    def regions(self) -> RegionsResponse:
        items = self.data.regions()
        return RegionsResponse(items=items, meta=self._meta(_period(self.data.dataset().years)))

    def territories(self, region: str | None = None, year: int | None = None) -> TerritoriesResponse:
        items = self.data.territories(region=region, year=year)
        period = str(year) if year is not None else _period(self.data.dataset().years)
        return TerritoriesResponse(items=items, meta=self._meta(period, year))

    def dashboard(self, territory_id: str, year: int | None = None) -> DashboardResponse:
        record = self.data.record(territory_id, year)
        analytics = self._analytics_for(record)

        rank: RankInfo | None = None
        if analytics is not None and analytics.pulse_score is not None:
            ranked, _ = self._ranked(record.year)
            position = next(i.position for i in ranked if i.territory_id == territory_id)
            rank = RankInfo(position=position, total=len(ranked), method="pulse_score_order")

        return DashboardResponse(
            territory=_ref(record),
            indicators=record.indicators,
            sources=record.sources,
            indicator_years=record.indicator_years,
            analytics=analytics,
            rank=rank,
            meta=self._meta(str(record.year), record.year),
        )

    def indicators(self, territory_id: str) -> IndicatorsResponse:
        history = self.data.history(territory_id)
        return IndicatorsResponse(
            territory=_ref(history[-1], with_year=False),
            history=history,
            meta=self._meta(_period([r.year for r in history])),
        )

    def ranking(self, region: str | None = None, year: int | None = None, limit: int | None = None) -> RankingResponse:
        target = year if year is not None else self.data.latest_year()
        items, unranked = self._ranked(target, region)
        return RankingResponse(
            year=target,
            total=len(items),
            method="pulse_score_order",
            items=items[:limit] if limit is not None else items,
            unranked=unranked,
            meta=self._meta(str(target) if target is not None else None, target),
        )

    def compare(self, ids_param: str, year: int | None = None) -> CompareResponse:
        ids = [part.strip() for part in ids_param.split(",") if part.strip()]
        if len(ids) != len(set(ids)):
            raise InvalidParameterError("Un même territoire est demandé plusieurs fois.", {"ids": ids})
        if not COMPARE_MIN <= len(ids) <= COMPARE_MAX:
            raise InvalidParameterError(
                f"La comparaison porte sur {COMPARE_MIN} à {COMPARE_MAX} territoires.",
                {"ids": ids, "count": len(ids)},
            )

        known = self.data.dataset().by_territory
        if unknown := [tid for tid in ids if tid not in known]:
            raise TerritoryNotFoundError(
                f"Territoire(s) inconnu(s) : {', '.join(unknown)}.", {"unknown_ids": unknown}
            )

        target = year if year is not None else self.data.latest_year()
        records: list[TerritorialRecord] = []
        missing_year: list[str] = []
        for tid in ids:
            try:
                records.append(self.data.record(tid, target))
            except YearNotAvailableError:
                missing_year.append(tid)
        if missing_year:
            raise YearNotAvailableError(
                f"Pas de donnée en {target} pour : {', '.join(missing_year)}.",
                {"year": target, "territory_ids": missing_year},
            )

        return CompareResponse(
            year=target,
            territories=[
                CompareItem(
                    territory=_ref(r),
                    indicators=r.indicators,
                    sources=r.sources,
                    indicator_years=r.indicator_years,
                    analytics=self._analytics_for(r),
                )
                for r in records
            ],
            meta=self._meta(str(target), target),
        )

    def recommendations(self, territory_id: str) -> RecommendationsResponse:
        record = self.data.record(territory_id)
        analytics = self._analytics_for(record)
        return RecommendationsResponse(
            territory=_ref(record),
            pulse_score=analytics.pulse_score if analytics else None,
            recommendations=analytics.recommendations if analytics else [],
            meta=self._meta(str(record.year), record.year),
        )

    def recommendations_list(
        self, region: str | None = None, priority: str | None = None
    ) -> RecommendationsListResponse:
        """Recommandations de tous les territoires de la dernière année.

        Le filtre `priority` compare la valeur exacte fournie par la Personne 2.
        Les territoires sans recommandation (après filtrage) ne sont pas listés.
        """
        year = self._analytics_year()
        results = self.analytics.results_or_empty()
        items: list[TerritoryRecommendations] = []
        for record in sorted(self.data.panel(year, region), key=lambda r: r.territory_name):
            result = results.get(record.territory_id)
            if result is None:
                continue
            recs = [r for r in result.recommendations if priority is None or r.priority == priority]
            if recs:
                items.append(
                    TerritoryRecommendations(
                        territory=_ref(record), pulse_score=result.pulse_score, recommendations=recs
                    )
                )
        return RecommendationsListResponse(
            items=items, meta=self._meta(str(year) if year is not None else None, year)
        )


@lru_cache(maxsize=1)
def get_api_service() -> ApiService:
    return ApiService(get_data_service(), get_analytics_service())
