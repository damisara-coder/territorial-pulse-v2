import { Link, useParams } from "react-router";

import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { SourceNote } from "../components/data/SourceNote";
import { VintageNote } from "../components/data/VintageNote";
import { PageHeader } from "../components/layout/PageHeader";
import { RecommendationCard } from "../components/recommendations/RecommendationCard";
import { AsyncContent } from "../components/states/AsyncContent";
import { Badge } from "../components/ui/Badge";
import { MissingValue } from "../components/ui/MissingValue";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { ScoreBreakdown } from "../charts/ScoreBreakdown";
import { TrendLabel } from "../components/data/TrendLabel";
import { EmptyState } from "../components/states/EmptyState";
import { formatRankInterval, reliabilityNotice } from "../lib/analytics";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatRank, formatScore } from "../lib/format";
import { formatIndicatorValue, getIndicator, orderIndicatorKeys, presentPriority } from "../lib/indicatorCatalog";
import { endpoints } from "../services/endpoints";
import type { AnalyticsSummaryResponse, DashboardResponse, IndicatorsResponse, RecommendationsResponse } from "../types/contracts";

// ---------------------------------------------------------------- liste des territoires

export function TerritoryIndexPage() {
  useDocumentTitle("Territoires");
  const territories = useApiQuery(endpoints.territories());

  return (
    <>
      <PageHeader title="Territoires" lead="Choisissez un territoire pour consulter ses indicateurs, leurs sources et les pistes d'action." />
      <Panel title="Territoires du panel">
        <AsyncContent
          result={territories}
          loadingShape="list"
          isEmpty={(data) => data.items.length === 0}
          empty={{ title: "Aucun territoire disponible", message: "Le fichier de données ne contient aucun territoire." }}
        >
          {(data) => (
            <ul className="grid gap-x-8 sm:grid-cols-2">
              {data.items.map((t) => (
                <li key={t.territory_id} className="border-b border-line">
                  <Link
                    to={`/territoires/${encodeURIComponent(t.territory_id)}`}
                    className="flex items-baseline justify-between gap-4 py-3 hover:text-pulse-strong"
                  >
                    <span className="font-medium">{t.territory_name}</span>
                    <span className="text-caption text-ink-3">{t.years_available.join(", ")}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </AsyncContent>
      </Panel>
    </>
  );
}

// ---------------------------------------------------------------- fiche territoire

function IndicatorsTable({ data }: { data: IndicatorsResponse }) {
  const history = data.history;
  const latest = history[history.length - 1];
  const keys = orderIndicatorKeys(history.flatMap((record) => Object.keys(record.indicators)));

  return (
    <Table caption={`Indicateurs de ${data.territory.territory_name} par année`}>
      <thead>
        <tr>
          <Th>Indicateur</Th>
          {history.map((record) => (
            <Th key={record.year} numeric>
              {record.year}
            </Th>
          ))}
          <Th>Source ({latest?.year})</Th>
        </tr>
      </thead>
      <tbody>
        {keys.map((key) => {
          const indicator = getIndicator(key);
          return (
            <tr key={key}>
              <Td className="max-w-[44ch]">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium text-ink">{indicator.label}</span>
                  {indicator.isAlternative && <Badge>Source alternative</Badge>}
                </div>
                {indicator.unit && <div className="text-caption text-ink-3">en {indicator.unit}</div>}
                {indicator.caveat && <p className="mt-1 text-caption text-ink-2">{indicator.caveat}</p>}
              </Td>
              {history.map((record) => {
                const formatted = formatIndicatorValue(key, record.indicators[key]);
                return (
                  <Td key={record.year} numeric>
                    {formatted === null ? (
                      <MissingValue />
                    ) : (
                      <>
                        <span className="font-medium text-ink">{formatted}</span>
                        <VintageNote
                          onlyIfNotable
                          className="block text-caption"
                          value={record.indicators[key]}
                          indicatorYear={record.indicator_years[key]}
                          referenceYear={record.year}
                        />
                      </>
                    )}
                  </Td>
                );
              })}
              <Td className="text-caption text-ink-2">{latest?.sources[key] ?? "—"}</Td>
            </tr>
          );
        })}
      </tbody>
    </Table>
  );
}

function PulseScorePanelContent({ data, summary }: { data: DashboardResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const { analytics, rank } = data;
  if (analytics === null) {
    return (
      <EmptyState
        title="Aucun résultat d'analyse"
        message="Le module d'analyse n'a pas produit de score pour ce territoire et cette période."
      />
    );
  }
  const notice = reliabilityNotice(analytics);
  const interval = formatRankInterval(rank?.rank_interval);
  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_2fr]">
      <div className="flex flex-col gap-3">
        <p className="flex items-baseline gap-1.5">
          <span className="text-figure font-semibold tracking-tight text-pulse-strong">{formatScore(analytics.pulse_score) ?? "—"}</span>
          <span className="text-small text-ink-2">/ 100</span>
        </p>
        <dl className="flex flex-col gap-1.5 text-small">
          {rank && (
            <div>
              <dt className="text-ink-3">Rang</dt>
              <dd className="text-ink">
                <span className="font-medium">{formatRank(rank.position)}</span> sur {rank.total}
                {interval && <span className="text-ink-2"> ({interval})</span>}
              </dd>
            </div>
          )}
          <div>
            <dt className="text-ink-3">Tendance</dt>
            <dd>
              <TrendLabel trend={analytics.trend} />
            </dd>
          </div>
          {analytics.typology && (
            <div>
              <dt className="text-ink-3">Profil</dt>
              <dd className="font-medium text-ink">{analytics.typology}</dd>
            </div>
          )}
        </dl>
        {notice && (
          <p className="font-medium text-small text-fictive-text">
            <span aria-hidden="true">⚠ </span>
            {notice}
          </p>
        )}
        {analytics.narrative && <p className="text-small text-ink">{analytics.narrative}</p>}
      </div>
      <div>
        <ScoreBreakdown
          scores={analytics.scores}
          weights={summary?.methodology?.weights}
          territoryName={data.territory.territory_name}
        />
        {summary?.methodology?.formula && (
          <p className="mt-3 text-caption text-ink-3">Formule du module d'analyse : {summary.methodology.formula}</p>
        )}
      </div>
    </div>
  );
}

function RecommendationsList({ data }: { data: RecommendationsResponse }) {
  const sorted = [...data.recommendations].sort(
    (a, b) => presentPriority(a.priority).order - presentPriority(b.priority).order,
  );
  return (
    <>
      <p className="mb-4 text-small text-ink-2">
        Pulse Score du territoire :{" "}
        <span className="font-semibold text-pulse-strong">{formatScore(data.pulse_score) ?? "non disponible"}</span>
        {data.pulse_score !== null && " / 100"}
      </p>
      <ul className="flex flex-col divide-y divide-line">
        {sorted.map((rec) => (
          <li key={rec.title} className="py-5 first:pt-0 last:pb-0">
            <RecommendationCard recommendation={rec} />
          </li>
        ))}
      </ul>
    </>
  );
}

export function TerritoryPage() {
  const { territoryId = "" } = useParams();
  const indicators = useApiQuery(endpoints.indicators(territoryId));
  const recommendations = useApiQuery(endpoints.recommendations(territoryId));
  const dashboard = useApiQuery(endpoints.dashboard(territoryId));
  const summary = useApiQuery(endpoints.analyticsSummary());
  const territory = indicators.data?.territory;
  useDocumentTitle(territory?.territory_name ?? "Territoire");

  return (
    <>
      <PageHeader
        title={territory?.territory_name ?? "Territoire"}
        lead="Indicateurs du territoire, leur provenance et les pistes d'action proposées par le module d'analyse."
        context={
          territory
            ? [
                { label: "Région", value: territory.region },
                { label: "Identifiant", value: territory.territory_id },
                { label: "Années disponibles", value: indicators.data?.history.map((r) => r.year).join(", ") ?? "—" },
              ]
            : []
        }
        actions={
          <Link to="/territoires" className="text-small font-medium text-pulse-strong hover:underline">
            Tous les territoires
          </Link>
        }
      />
      <div className="flex flex-col gap-6">
        <Panel
          title="Pulse Score"
          description="Score calculé par le module d'analyse, relatif au panel de territoires, et ce qui le compose."
          actions={<AnalyticsFictiveBadge />}
        >
          <AsyncContent result={dashboard} loadingShape="block">
            {(data) => <PulseScorePanelContent data={data} summary={summary.data} />}
          </AsyncContent>
        </Panel>

        <Panel
          title="Indicateurs"
          description="Valeurs publiées par les sources officielles et alternatives. « Non mesuré » signifie que la donnée n'existe pas à ce niveau : ce n'est pas zéro."
          footnote={indicators.data && <SourceNote meta={indicators.data.meta} />}
        >
          <AsyncContent
            result={indicators}
            loadingShape="table"
            isEmpty={(data) => data.history.length === 0}
            empty={{ title: "Aucune donnée pour ce territoire" }}
          >
            {(data) => <IndicatorsTable data={data} />}
          </AsyncContent>
        </Panel>

        <Panel
          title="Recommandations"
          actions={<AnalyticsFictiveBadge />}
          description="Pistes à étudier, classées par priorité. Elles ne constituent pas une décision automatique."
        >
          <AsyncContent
            result={recommendations}
            loadingShape="list"
            isEmpty={(data) => data.recommendations.length === 0}
            empty={{
              title: "Aucune recommandation",
              message: "Le module d'analyse n'a produit aucune recommandation pour ce territoire, ou ses résultats ne sont pas disponibles.",
            }}
          >
            {(data) => <RecommendationsList data={data} />}
          </AsyncContent>
        </Panel>
      </div>
    </>
  );
}
