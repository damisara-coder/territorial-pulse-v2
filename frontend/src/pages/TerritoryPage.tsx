import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router";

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
import { WeightAllocation } from "../charts/WeightAllocation";
import { RankTrack } from "../charts/RankTrack";
import { TerritorySwitcher } from "../components/territory/TerritorySwitcher";
import { AnimatedNumber } from "../components/ui/AnimatedNumber";
import { Icon } from "../components/ui/Icon";
import { Notice } from "../components/ui/Notice";
import { useGlobalSelection } from "../context/GlobalSelection";
import { cn } from "../lib/cn";
import { seqColor, stepOf } from "../lib/colors";
import { readExposure, readGapToRegionalMean, readInvestment, readLever, readTypologyExplanation } from "../lib/engine";
import { componentExtremes, neighbors } from "../lib/insights";
import { maxAbsDelta, scenarioViews, signedPoints } from "../lib/stress";
import { DivergingBars } from "../charts/DivergingBars";
import { ConsequencePanel, StressWarning } from "../components/stress/StressParts";
import { TrendLabel } from "../components/data/TrendLabel";
import { EmptyState } from "../components/states/EmptyState";
import { formatCoverage, formatRankInterval, reliabilityNotice } from "../lib/analytics";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatNumber, formatRank, formatScore } from "../lib/format";
import { formatIndicatorValue, getIndicator, orderIndicatorKeys, presentPriority } from "../lib/indicatorCatalog";
import { ApiError } from "../services/apiClient";
import { endpoints } from "../services/endpoints";
import { ErrorState } from "../components/states/ErrorState";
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

const SECTIONS = [
  { id: "synthese", label: "Synthèse" },
  { id: "composantes", label: "Composantes" },
  { id: "forces", label: "Forces et vigilance" },
  { id: "recommandations", label: "Recommandations" },
  { id: "crash-test", label: "Crash test" },
  { id: "moteur", label: "Moteur d'analyse" },
  { id: "indicateurs", label: "Indicateurs" },
] as const;

/** Sommaire collant : section visible mise en évidence au défilement. */
function SectionNav() {
  const [current, setCurrent] = useState<string>(SECTIONS[0].id);
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
        if (visible) setCurrent(visible.target.id);
      },
      { rootMargin: "-140px 0px -55% 0px" },
    );
    for (const section of SECTIONS) {
      const element = document.getElementById(section.id);
      if (element) observer.observe(element);
    }
    return () => observer.disconnect();
  }, []);
  return (
    <nav aria-label="Sections de la fiche" className="sticky top-16 z-10 -mx-1 overflow-x-auto border-b border-line bg-paper/85 px-1 py-2 backdrop-blur-md">
      <ul className="flex gap-1">
        {SECTIONS.map((section) => (
          <li key={section.id}>
            <a
              href={`#${section.id}`}
              aria-current={current === section.id ? "location" : undefined}
              className={cn(
                "block whitespace-nowrap rounded-full px-3 py-1 text-small transition-colors",
                current === section.id ? "bg-pulse-wash font-medium text-pulse-strong" : "text-ink-2 hover:bg-surface-2 hover:text-ink",
              )}
            >
              {section.label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function Fact({ label, children, hint }: { label: string; children: ReactNode; hint?: ReactNode }) {
  return (
    <div className="rounded-control border border-line bg-surface-2/50 p-3">
      <dt className="text-caption text-ink-3">{label}</dt>
      <dd className="mt-0.5 text-small font-medium text-ink">{children}</dd>
      {hint && <dd className="mt-0.5 text-caption text-ink-2">{hint}</dd>}
    </div>
  );
}

/** Score, rang et intervalle, profil, fiabilité et couverture : la lecture en 10 secondes. */
function Synthesis({ data }: { data: DashboardResponse }) {
  const { analytics, rank } = data;
  if (!analytics) {
    return <EmptyState title="Aucun résultat d'analyse" message="Le module d'analyse n'a pas produit de score pour ce territoire et cette période." />;
  }
  const notice = reliabilityNotice(analytics);
  const interval = rank?.rank_interval;
  const score = analytics.pulse_score;
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div className="flex flex-col gap-4">
        <div className="flex items-end gap-5">
          <p className="flex items-baseline gap-1.5">
            <span className="text-figure font-semibold tracking-tight text-pulse-strong">
              {score === null ? "—" : <AnimatedNumber value={score} format={(n) => formatNumber(n, 1) ?? ""} />}
            </span>
            <span className="text-small text-ink-2">/ 100</span>
          </p>
          {rank && (
            <p className="pb-2 text-small text-ink-2">
              <span className="text-title font-semibold text-ink">{formatRank(rank.position)}</span> sur {rank.total}
            </p>
          )}
        </div>
        {score !== null && (
          <div className="h-2 overflow-hidden rounded-full bg-surface-3" aria-hidden="true">
            <div className="h-full rounded-full transition-[width] duration-700" style={{ width: `${score}%`, backgroundColor: seqColor(stepOf(score, [0, 100])) }} />
          </div>
        )}
        {rank && interval && interval.length === 2 && (
          <div>
            <p className="mb-1.5 text-caption text-ink-2">{formatRankInterval(interval)}</p>
            <RankTrack position={rank.position} interval={interval} total={rank.total} large />
          </div>
        )}
        {analytics.narrative && <p className="text-small text-ink">{analytics.narrative}</p>}
      </div>
      <dl className="grid content-start gap-3 sm:grid-cols-2">
        <Fact label="Profil territorial (typologie du moteur)" hint={readTypologyExplanation(analytics) ?? undefined}>
          {analytics.typology ?? "Non classé"}
        </Fact>
        <Fact label="Couverture de l'indice" hint={notice ?? "Indice calculé sur des composantes mesurées."}>
          <span className={analytics.reliable === false ? "text-fictive-text" : undefined}>
            {formatCoverage(analytics.coverage) ?? "non déclarée"} du poids mesuré
          </span>
        </Fact>
        <Fact label="Fiabilité déclarée par le moteur">{analytics.reliable === null ? "Non déclarée" : analytics.reliable ? "Fiable" : "Indice partiel"}</Fact>
        <Fact label="Tendance">
          <TrendLabel trend={analytics.trend} />
        </Fact>
      </dl>
    </div>
  );
}

/** Forces et points de vigilance : uniquement des valeurs et des textes du moteur. */
function Strengths({ data, weights }: { data: DashboardResponse; weights: Record<string, number> | null | undefined }) {
  const analytics = data.analytics;
  if (!analytics) return <EmptyState title="Aucun résultat d'analyse" />;
  const extremes = componentExtremes(analytics.scores, weights);
  const gap = readGapToRegionalMean(analytics);
  const exposure = readExposure(analytics);
  const lever = readLever(analytics);
  const pct = (w: number | null) => (w === null ? "" : ` · poids ${formatNumber(w * 100, 0)} %`);
  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 md:grid-cols-2">
        <div className="lift rounded-panel border border-line bg-surface-2/50 p-4" style={{ boxShadow: "inset 3px 0 0 var(--color-good)" }}>
          <p className="text-caption font-medium text-good">Force</p>
          {extremes ? (
            <>
              <p className="mt-1 text-small font-semibold text-ink">{extremes.strongest.label}</p>
              <p className="text-caption text-ink-2">
                Score {formatScore(extremes.strongest.score)} / 100{pct(extremes.strongest.weight)}
              </p>
            </>
          ) : (
            <p className="mt-1 text-small text-ink-2">Moins de deux composantes mesurées : pas de comparaison possible.</p>
          )}
          {gap !== null && (
            <p className="mt-2 text-caption text-ink-2">
              Écart à la moyenne régionale : <span className="font-medium text-ink tabular-nums">{gap > 0 ? "+" : ""}{formatNumber(gap, 1)} pts</span>
            </p>
          )}
        </div>
        <div className="lift rounded-panel border border-line bg-surface-2/50 p-4" style={{ boxShadow: "inset 3px 0 0 var(--color-critical)" }}>
          <p className="text-caption font-medium text-critical">Point de vigilance</p>
          {extremes ? (
            <>
              <p className="mt-1 text-small font-semibold text-ink">{extremes.weakest.label}</p>
              <p className="text-caption text-ink-2">
                Score {formatScore(extremes.weakest.score)} / 100{pct(extremes.weakest.weight)}
              </p>
            </>
          ) : (
            <p className="mt-1 text-small text-ink-2">Moins de deux composantes mesurées.</p>
          )}
          {exposure?.worstLabel && (
            <p className="mt-2 text-caption text-ink-2">
              Choc le plus coûteux : <span className="text-ink">{exposure.worstLabel}</span>
              {exposure.worstLoss !== null && <span className="tabular-nums"> ({formatNumber(exposure.worstLoss, 1)} pts)</span>}
            </p>
          )}
        </div>
      </div>
      {readTypologyExplanation(analytics) && (
        <p className="rounded-control border border-line p-3 text-small text-ink">
          <span className="mb-1 block text-caption text-ink-3">Lecture du module d'analyse</span>
          {readTypologyExplanation(analytics)}
        </p>
      )}
      {lever && <Notice title="Levier pour gagner 5 points">{lever.message}</Notice>}
      <p className="text-caption text-ink-3">
        Force et point de vigilance : composantes mesurées de score le plus haut et le plus bas (scores du moteur). Les composantes non mesurées ne sont pas comparées.
      </p>
    </div>
  );
}

/** Crash test du territoire : variation dans les 7 scénarios et explication du scénario choisi. */
function TerritoryStress({ territoryId, summary }: { territoryId: string; summary: AnalyticsSummaryResponse | undefined }) {
  const navigate = useNavigate();
  const stress = summary?.stress_test ?? null;
  const info = stress?.territories[territoryId];
  const [chosen, setChosen] = useState<string | null>(null);
  if (!stress || !info) {
    return <EmptyState title="Crash test indisponible" message="Le module d'analyse n'a pas fourni de crash-test pour ce territoire : aucun scénario n'est affiché." />;
  }
  const views = scenarioViews(stress);
  const scenarioKey = chosen && stress.scenarios[chosen] ? chosen : info.worst_scenario;
  return (
    <div className="flex flex-col gap-5">
      <StressWarning />
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Fact label="Résilience (relative au panel)" hint={info.profile}>
          {formatScore(info.resilience)} / 100
        </Fact>
        <Fact label="Perte moyenne (scénarios de crise)">{signedPoints(info.mean_loss)}</Fact>
        <Fact label="Pire scénario" hint={signedPoints(info.worst_loss)}>
          {info.worst_scenario_label}
        </Fact>
        <Fact label="Exposition la plus forte" hint="Canal de plus forte exposition dans le moteur">
          {info.main_exposure_label ?? "—"}
        </Fact>
      </dl>
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,6fr)_minmax(0,5fr)]">
        <div>
          <p className="mb-2 text-caption text-ink-3">Variation du Pulse Score dans chaque scénario (cliquez pour l'explication)</p>
          <DivergingBars
            ariaLabel={`Variation du Pulse Score de ${info.territory_name} dans chaque scénario`}
            maxAbs={maxAbsDelta(stress)}
            selectedId={scenarioKey}
            onSelect={setChosen}
            rows={views.flatMap((v) => {
              const row = v.rows.find((r) => r.territory_id === territoryId);
              return row
                ? [{ id: v.key, label: v.label, value: row.delta, before: row.tpi_before, after: row.tpi_after, rankBefore: row.rank_before, rankAfter: row.rank_after, hint: v.positive ? "Scénario favorable" : `rang ${row.rank_before} → ${row.rank_after}` }]
                : [];
            })}
          />
          <button
            type="button"
            onClick={() => navigate(`/crash-test?scenario=${encodeURIComponent(scenarioKey)}&t=${encodeURIComponent(territoryId)}`)}
            className="mt-3 inline-flex items-center gap-1.5 text-small font-medium text-pulse-strong hover:underline"
          >
            <Icon name="stress" /> Ouvrir dans le Crash Test géopolitique
          </button>
        </div>
        <div className="rounded-panel border border-line p-4">
          <ConsequencePanel stress={stress} scenarioKey={scenarioKey} territoryId={territoryId} indicators={summary?.methodology?.indicators} />
        </div>
      </div>
    </div>
  );
}

/** Informations complémentaires du moteur : priorité d'investissement, exposition aux chocs, méthode. */
function EngineDetails({ data, summary }: { data: DashboardResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const analytics = data.analytics;
  if (!analytics) return <EmptyState title="Aucun résultat d'analyse" />;
  const investment = readInvestment(analytics);
  const exposure = readExposure(analytics);
  return (
    <div className="flex flex-col gap-4">
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {investment?.quadrant && (
          <Fact label="Priorité d'investissement" hint={investment.priorityRank !== null ? `${formatRank(investment.priorityRank)} sur ${data.rank?.total ?? "—"} territoires` : undefined}>
            {investment.quadrant}
          </Fact>
        )}
        {investment?.priorityIndex !== null && investment?.priorityIndex !== undefined && (
          <Fact label="Indice de priorité">{formatNumber(investment.priorityIndex, 1)}</Fact>
        )}
        {exposure?.resilience !== null && exposure?.resilience !== undefined && (
          <Fact label="Résilience aux chocs (relative au panel)" hint={exposure.profile ?? undefined}>
            {formatScore(exposure.resilience)} / 100
          </Fact>
        )}
        {exposure?.mainExposureLabel && (
          <Fact label="Canal d'exposition principal" hint={exposure.meanLoss !== null ? `Perte moyenne : ${formatNumber(exposure.meanLoss, 1)} pts` : undefined}>
            {exposure.mainExposureLabel}
          </Fact>
        )}
      </dl>
      {summary?.methodology?.formula && <p className="text-caption text-ink-3">Formule du module d'analyse : {summary.methodology.formula}</p>}
      <p className="text-caption text-ink-3">Période analysée : {analytics.period ?? "non déclarée"}. Une seule période est disponible : aucune évolution n'est simulée.</p>
    </div>
  );
}

export function TerritoryPage() {
  const { territoryId = "" } = useParams();
  const navigate = useNavigate();
  const { profile } = useGlobalSelection();
  const indicators = useApiQuery(endpoints.indicators(territoryId));
  const recommendations = useApiQuery(endpoints.recommendations(territoryId));
  const dashboard = useApiQuery(endpoints.dashboard(territoryId));
  const summary = useApiQuery(endpoints.analyticsSummary());
  const ranking = useApiQuery(endpoints.ranking());
  const territory = indicators.data?.territory ?? dashboard.data?.territory;
  useDocumentTitle(territory?.territory_name ?? "Territoire");
  const weights = summary.data?.methodology?.weights;

  const items = useMemo(() => (ranking.data?.items ?? []).map((r) => ({ id: r.territory_id, name: r.territory_name, position: r.position })), [ranking.data]);
  const sheetUrl = useCallback(
    (id: string) => {
      const params = new URLSearchParams({ t: id });
      if (profile) params.set("profil", profile);
      return `/territoires/${encodeURIComponent(id)}?${params.toString()}`;
    },
    [profile],
  );
  const select = useCallback((id: string) => navigate(sheetUrl(id)), [navigate, sheetUrl]);
  const next = neighbors(items.map((i) => i.id), territoryId).next;

  return (
    <>
      <PageHeader
        title={territory?.territory_name ?? "Territoire"}
        lead="Tout ce que le module d'analyse dit de ce territoire : score, composantes mesurées ou non, forces, points de vigilance, recommandations et indicateurs sources."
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
          <div className="flex flex-wrap items-center gap-3">
            {items.length > 1 && <TerritorySwitcher items={items} currentId={territoryId} onSelect={select} keyboard className="w-full sm:w-80" />}
            {next && (
              <Link to={`/comparer?ids=${encodeURIComponent(territoryId)},${encodeURIComponent(next)}&t=${encodeURIComponent(territoryId)}`} className="inline-flex items-center gap-1.5 rounded-control border border-line-strong px-3 py-1.5 text-small text-ink transition-all hover:bg-surface-2 active:scale-[0.98]">
                <Icon name="compare" /> Comparer
              </Link>
            )}
            <Link to={`/?t=${encodeURIComponent(territoryId)}`} className="inline-flex items-center gap-1.5 text-small font-medium text-pulse-strong hover:underline">
              <Icon name="map" /> Voir sur la carte
            </Link>
          </div>
        }
      />
      {dashboard.status === "error" && dashboard.error instanceof ApiError && dashboard.error.code === "territory_not_found" ? (
        <Panel>
          <ErrorState error={dashboard.error} />
          <Link to="/territoires" className="mt-4 inline-flex items-center gap-1.5 text-small font-medium text-pulse-strong hover:underline">
            <Icon name="back" /> Tous les territoires
          </Link>
        </Panel>
      ) : (
      <>
      <SectionNav />
      <div key={territoryId} className="mt-5 flex flex-col gap-6">
        <section id="synthese" className="section-anchor">
          <Panel title="Synthèse" description="Score calculé par le module d'analyse, relatif au panel de territoires." actions={<AnalyticsFictiveBadge />}>
            <AsyncContent result={dashboard} loadingShape="block">
              {(data) => <Synthesis data={data} />}
            </AsyncContent>
          </Panel>
        </section>

        <section id="composantes" className="section-anchor">
          <Panel title="Les cinq composantes" description="Poids de chaque composante dans l'indice, score des composantes mesurées ; une composante non mesurée n'est jamais comptée comme zéro." delay={1}>
            <AsyncContent result={dashboard} loadingShape="block">
              {(data) =>
                data.analytics ? (
                  <div className="flex flex-col gap-5">
                    {weights && <WeightAllocation scores={data.analytics.scores} weights={weights} coverage={data.analytics.coverage} />}
                    <ScoreBreakdown scores={data.analytics.scores} weights={weights} territoryName={data.territory.territory_name} />
                  </div>
                ) : (
                  <EmptyState title="Aucun résultat d'analyse" />
                )
              }
            </AsyncContent>
          </Panel>
        </section>

        <section id="forces" className="section-anchor">
          <Panel title="Forces et points de vigilance" actions={<AnalyticsFictiveBadge />} delay={2}>
            <AsyncContent result={dashboard} loadingShape="block">
              {(data) => <Strengths data={data} weights={weights} />}
            </AsyncContent>
          </Panel>
        </section>

        <section id="recommandations" className="section-anchor">
          <Panel title="Recommandations prioritaires" actions={<AnalyticsFictiveBadge />} description="Pistes à étudier, classées par priorité. Elles ne constituent pas une décision automatique.">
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
        </section>

        <section id="crash-test" className="section-anchor">
          <Panel title="Crash test géopolitique" description="Ce que deviendrait le Pulse Score du territoire dans chacun des 7 scénarios du module d'analyse, et pourquoi." actions={<AnalyticsFictiveBadge />}>
            <TerritoryStress territoryId={territoryId} summary={summary.data} />
          </Panel>
        </section>

        <section id="moteur" className="section-anchor">
          <Panel title="Informations du moteur d'analyse" description="Champs complémentaires produits par le module d'analyse (Personne 2), affichés tels quels." actions={<AnalyticsFictiveBadge />}>
            <AsyncContent result={dashboard} loadingShape="tiles">
              {(data) => <EngineDetails data={data} summary={summary.data} />}
            </AsyncContent>
          </Panel>
        </section>

        <section id="indicateurs" className="section-anchor">
          <Panel
            title="Indicateurs"
            description="Valeurs publiées par les sources officielles et alternatives. « Non mesuré » signifie que la donnée n'existe pas à ce niveau : ce n'est pas zéro."
            footnote={indicators.data && <SourceNote meta={indicators.data.meta} />}
          >
            <AsyncContent result={indicators} loadingShape="table" isEmpty={(data) => data.history.length === 0} empty={{ title: "Aucune donnée pour ce territoire" }}>
              {(data) => <IndicatorsTable data={data} />}
            </AsyncContent>
          </Panel>
        </section>
      </div>
      </>
      )}
    </>
  );
}
