import { Link, useSearchParams } from "react-router";

import { SourceNote } from "../components/data/SourceNote";
import { TrendLabel } from "../components/data/TrendLabel";
import { VintageNote } from "../components/data/VintageNote";
import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { PageHeader } from "../components/layout/PageHeader";
import { RecommendationCard } from "../components/recommendations/RecommendationCard";
import { AsyncContent } from "../components/states/AsyncContent";
import { EmptyState } from "../components/states/EmptyState";
import { Notice } from "../components/ui/Notice";
import { Panel } from "../components/ui/Panel";
import { Select } from "../components/ui/Select";
import { StatTile } from "../components/ui/StatTile";
import { Table, Td, Th } from "../components/ui/Table";
import { ScoreBar } from "../charts/ScoreBar";
import { useApiQuery } from "../hooks/useApiQuery";
import { formatRankInterval, reliabilityNotice } from "../lib/analytics";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { cn } from "../lib/cn";
import { formatDate, formatNumber, formatRank, formatScore } from "../lib/format";
import { formatIndicatorValue, getIndicator, presentPriority, presentTrend } from "../lib/indicatorCatalog";
import { endpoints } from "../services/endpoints";
import type { DashboardResponse, RankingResponse } from "../types/contracts";

const KPI_INDICATORS = ["unemployment_rate", "establishment_count", "population"] as const;

function sourceLabel(source: string | null | undefined): string {
  if (!source) return "Source non renseignée";
  return source === "MOCK" ? "Source : MOCK (valeur fictive)" : `Source : ${source}`;
}

function KpiRow({ data }: { data: DashboardResponse }) {
  const { analytics, rank, meta } = data;
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <StatTile
        primary
        label="Pulse Score"
        labelAside={<AnalyticsFictiveBadge />}
        value={formatScore(analytics?.pulse_score)}
        unit="/ 100"
        missingReason="Aucun résultat du module d'analyse pour ce territoire et cette période."
        context={
          analytics && (
            <div className="flex flex-col gap-1">
              {rank && (
                <span>
                  <span className="font-medium text-ink">{formatRank(rank.position)}</span> sur {rank.total} territoires
                  {formatRankInterval(rank.rank_interval) && (
                    <span className="block text-caption text-ink-3">{formatRankInterval(rank.rank_interval)}</span>
                  )}
                </span>
              )}
              <TrendLabel trend={analytics.trend} />
              {reliabilityNotice(analytics) && (
                <span className="font-medium text-fictive-text">
                  <span aria-hidden="true">⚠ </span>
                  {reliabilityNotice(analytics)}
                </span>
              )}
            </div>
          )
        }
        footnote={`Score relatif au panel de ${meta.panel_size} territoires, calculé par le module d'analyse.`}
      />
      {KPI_INDICATORS.map((key) => {
        const indicator = getIndicator(key);
        return (
          <StatTile
            key={key}
            label={indicator.label}
            value={formatIndicatorValue(key, data.indicators[key])}
            unit={indicator.unit || undefined}
            context={
              <VintageNote value={data.indicators[key]} indicatorYear={data.indicator_years[key]} referenceYear={data.territory.year} />
            }
            footnote={data.indicators[key] == null ? undefined : sourceLabel(data.sources[key])}
          />
        );
      })}
    </div>
  );
}

function RankingTable({
  data,
  selectedId,
  onSelect,
}: {
  data: RankingResponse;
  selectedId: string | null;
  onSelect: (territoryId: string) => void;
}) {
  const hasIntervals = data.items.some((item) => item.rank_interval);
  // Sans aucune tendance calculée, une colonne répétant « non calculable » n'apporte rien : on le dit une fois.
  const hasTrends = data.items.some((item) => presentTrend(item.trend).computed);
  return (
    <>
      <Table caption={`Classement des territoires selon le Pulse Score, ${data.year ?? ""}`}>
        <thead>
          <tr>
            <Th numeric className="w-14">
              Rang
            </Th>
            <Th>Territoire</Th>
            <Th>Pulse Score (sur 100)</Th>
            {hasIntervals && <Th numeric>Rang possible</Th>}
            {hasTrends && <Th>Tendance</Th>}
          </tr>
        </thead>
        <tbody>
          {data.items.map((item) => {
            const selected = item.territory_id === selectedId;
            return (
              <tr key={item.territory_id} aria-current={selected ? "true" : undefined} className={cn(selected && "bg-pulse-wash")}>
                <Td numeric className={cn(selected && "font-semibold")}>
                  {item.position}
                </Td>
                <Td>
                  <button
                    type="button"
                    onClick={() => onSelect(item.territory_id)}
                    className={cn("text-left hover:underline", selected ? "font-semibold text-pulse-strong" : "text-ink")}
                  >
                    {item.territory_name}
                  </button>
                </Td>
                <Td>
                  <ScoreBar value={item.pulse_score} emphasis={selected} />
                </Td>
                {hasIntervals && (
                  <Td numeric className="text-ink-2" title="Rangs possibles selon l'analyse de sensibilité aux poids">
                    {item.rank_interval && item.rank_interval[0] !== item.rank_interval[1]
                      ? `${item.rank_interval[0]} à ${item.rank_interval[1]}`
                      : "stable"}
                  </Td>
                )}
                {hasTrends && (
                  <Td>
                    <TrendLabel trend={item.trend} />
                  </Td>
                )}
              </tr>
            );
          })}
        </tbody>
      </Table>
      {!hasTrends && data.items.length > 0 && (
        <p className="mt-3 text-small text-ink-2">
          Tendances non calculables : les données ne couvrent qu'une période.
        </p>
      )}
      {data.method === "analytics_rank" && (
        <p className="mt-3 text-small text-ink-2">
          Rang calculé par le module d'analyse. « Rang possible » : rangs obtenus en faisant varier les poids de l'indice.
        </p>
      )}
      {data.unranked.length > 0 && (
        <p className="mt-3 text-small text-ink-2">
          Sans score, donc non classés : {data.unranked.map((t) => t.territory_name).join(", ")}.
        </p>
      )}
    </>
  );
}

function PriorityRecommendations({ data }: { data: DashboardResponse }) {
  if (data.analytics === null) {
    return (
      <EmptyState
        title="Aucune analyse disponible"
        message="Le module d'analyse n'a pas produit de résultat pour ce territoire et cette période."
      />
    );
  }
  const sorted = [...data.analytics.recommendations].sort(
    (a, b) => presentPriority(a.priority).order - presentPriority(b.priority).order,
  );
  if (sorted.length === 0) {
    return <EmptyState title="Aucune recommandation" message="Aucun signal n'a déclenché de recommandation pour ce territoire." />;
  }
  return (
    <div className="flex flex-col">
      <ul className="flex flex-col divide-y divide-line">
        {sorted.slice(0, 3).map((rec) => (
          <li key={rec.title} className="py-4 first:pt-0">
            <RecommendationCard recommendation={rec} compact />
          </li>
        ))}
      </ul>
      <Link to={`/territoires/${encodeURIComponent(data.territory.territory_id)}`} className="mt-2 text-small font-medium text-pulse-strong hover:underline">
        Voir le détail et les pistes d'action pour {data.territory.territory_name}
      </Link>
    </div>
  );
}

export function OverviewPage() {
  useDocumentTitle("Vue d'ensemble");
  const [params, setParams] = useSearchParams();
  const territories = useApiQuery(endpoints.territories());
  const ranking = useApiQuery(endpoints.ranking());
  const summary = useApiQuery(endpoints.analyticsSummary());
  const engine = summary.data?.available ? summary.data : null;
  const regionalTpi = engine?.region_summary?.regional_tpi;

  const items = territories.data?.items ?? [];
  // Par défaut : le premier territoire de la table de référence du contrat (TNG-01), pas le premier par ordre alphabétique.
  const defaultId = [...items].sort((a, b) => a.territory_id.localeCompare(b.territory_id))[0]?.territory_id ?? null;
  const selectedId = params.get("territoire") ?? defaultId;
  const dashboard = useApiQuery(selectedId ? endpoints.dashboard(selectedId) : null);
  const current = dashboard.data;
  const selectTerritory = (territoryId: string) => setParams({ territoire: territoryId });

  return (
    <>
      <PageHeader
        title="Vue d'ensemble"
        lead="La situation économique de chaque territoire de la région, et les pistes à examiner en priorité."
        context={[
          { label: "Région", value: current?.territory.region ?? "—" },
          { label: "Période", value: current?.meta.period ?? "—" },
          { label: "Mise à jour des données", value: formatDate(current?.meta.territorial_data.generated_at) ?? "non déclarée" },
          ...(regionalTpi !== null && regionalTpi !== undefined
            ? [{ label: "Pulse Score régional", value: `${formatNumber(regionalTpi, 1)} / 100` }]
            : []),
        ]}
        actions={
          items.length > 0 &&
          selectedId && (
            <Select
              label="Territoire"
              value={selectedId}
              onChange={(event) => selectTerritory(event.target.value)}
              options={items.map((t) => ({ value: t.territory_id, label: t.territory_name }))}
            />
          )
        }
      />

      <AsyncContent
        result={territories}
        loadingShape="tiles"
        isEmpty={(data) => data.items.length === 0}
        empty={{ title: "Aucun territoire disponible", message: "Le fichier de données ne contient aucun territoire." }}
      >
        {() => (
          <div className="flex flex-col gap-6">
            {engine?.engine_meta?.index_notice && (
              <Notice tone="caution" title="Lecture de l'indice">
                {engine.engine_meta.index_notice}
              </Notice>
            )}
            <AsyncContent result={dashboard} loadingShape="tiles">
              {(data) => <KpiRow data={data} />}
            </AsyncContent>

            <div className="grid items-start gap-6 lg:grid-cols-[3fr_2fr]">
              <Panel
                title="Classement du panel"
                actions={<AnalyticsFictiveBadge />}
                description="Territoires triés par Pulse Score. Sélectionnez un territoire pour afficher ses indicateurs."
                footnote={ranking.data && <SourceNote meta={ranking.data.meta} />}
              >
                <AsyncContent
                  result={ranking}
                  loadingShape="table"
                  isEmpty={(data) => data.items.length === 0 && data.unranked.length === 0}
                  empty={{ title: "Aucun territoire classé", message: "Aucun Pulse Score n'est disponible pour cette période." }}
                >
                  {(data) => <RankingTable data={data} selectedId={selectedId} onSelect={selectTerritory} />}
                </AsyncContent>
              </Panel>

              <Panel
                title="Pistes à examiner"
                actions={<AnalyticsFictiveBadge />}
                description={
                  current ? (
                    <>
                      Recommandations les plus prioritaires pour <span className="font-medium text-ink">{current.territory.territory_name}</span>.
                    </>
                  ) : undefined
                }
                footnote="Produites par le module d'analyse : ce sont des pistes à étudier, pas des décisions."
              >
                <AsyncContent result={dashboard} loadingShape="list">
                  {(data) => <PriorityRecommendations data={data} />}
                </AsyncContent>
              </Panel>
            </div>
          </div>
        )}
      </AsyncContent>
    </>
  );
}
