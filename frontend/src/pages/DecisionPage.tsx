import { useMemo, type ReactNode } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";

import { ChartFrame } from "../charts/ChartFrame";
import { DivergingLegend, StressMatrix } from "../charts/StressMatrix";
import { STRESS_WARNING } from "../components/stress/StressParts";
import { maxAbsDelta, scenarioViews } from "../lib/stress";

import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { PriorityBadge } from "../components/data/PriorityBadge";
import { SourceNote } from "../components/data/SourceNote";
import { PageHeader } from "../components/layout/PageHeader";
import { RecommendationCard } from "../components/recommendations/RecommendationCard";
import { AsyncContent } from "../components/states/AsyncContent";
import { Icon } from "../components/ui/Icon";
import { Notice } from "../components/ui/Notice";
import { Select } from "../components/ui/Select";
import { useGlobalSelection } from "../context/GlobalSelection";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { usePanel } from "../hooks/usePanel";
import { formatRankInterval, reliabilityNotice } from "../lib/analytics";
import { cn } from "../lib/cn";
import { filterByProfile, readExposure, readInvestment, readLever, readTypologyExplanation } from "../lib/engine";
import { formatNumber, formatRank, formatScore } from "../lib/format";
import { presentPriority } from "../lib/indicatorCatalog";
import { endpoints } from "../services/endpoints";
import type { DashboardResponse } from "../types/contracts";

/** Valeurs de priorité du moteur ; le filtre transmet la valeur exacte. */
const PRIORITY_OPTIONS = [
  { value: "", label: "Toutes les priorités" },
  { value: "high", label: "Priorité haute" },
  { value: "medium", label: "Priorité moyenne" },
  { value: "low", label: "Priorité basse" },
];

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-caption font-medium text-ink-3">{label}</dt>
      <dd className="mt-0.5 text-small text-ink">{children}</dd>
    </div>
  );
}

function DecisionCard({ row, priority, focused, index }: { row: DashboardResponse; priority: string; focused: boolean; index: number }) {
  const { withGlobals } = useGlobalSelection();
  const a = row.analytics;
  if (!a) return null;
  const notice = reliabilityNotice(a);
  const explanation = readTypologyExplanation(a);
  const lever = readLever(a);
  const exposure = readExposure(a);
  const investment = readInvestment(a);
  const recommendations = [...a.recommendations]
    .filter((r) => !priority || r.priority === priority)
    .sort((x, y) => presentPriority(x.priority).order - presentPriority(y.priority).order);
  const id = encodeURIComponent(row.territory.territory_id);

  return (
    <article
      className={cn("card animate-rise overflow-hidden", focused && "border-focus/60 shadow-[inset_3px_0_0_var(--color-focus)]")}
      style={{ animationDelay: `${Math.min(index, 6) * 70}ms` }}
      aria-labelledby={`decision-${id}`}
    >
      <div className="grid gap-5 p-5 lg:grid-cols-[minmax(0,15rem)_minmax(0,1fr)_minmax(0,1.2fr)]">
        <div className="flex flex-col gap-2">
          <div className="flex items-start justify-between gap-2">
            <h2 id={`decision-${id}`} className="text-lead font-semibold text-ink">
              {row.territory.territory_name}
            </h2>
            {investment?.priorityRank && (
              <span className="rounded-full bg-surface-3 px-2 py-0.5 text-caption text-ink-2" title="Rang de priorité d'investissement calculé par le module d'analyse">
                priorité n°{investment.priorityRank}
              </span>
            )}
          </div>
          {a.typology && <p className="text-small text-ink-2">{a.typology}</p>}
          <p className="flex items-baseline gap-1">
            <span className="text-display font-semibold text-pulse-strong tabular-nums">{formatScore(a.pulse_score) ?? "—"}</span>
            <span className="text-small text-ink-3">/ 100</span>
          </p>
          {row.rank && (
            <p className="text-small text-ink-2">
              {formatRank(row.rank.position)} sur {row.rank.total}
              {formatRankInterval(row.rank.rank_interval) && <span className="block text-caption text-ink-3">{formatRankInterval(row.rank.rank_interval)}</span>}
            </p>
          )}
          {notice && <p className="text-caption font-medium text-fictive-text">⚠ {notice}</p>}
          <Link to={withGlobals(`/territoires/${id}`)} className="mt-1 inline-flex items-center gap-1.5 text-small font-medium text-pulse-strong hover:underline">
            Fiche du territoire <Icon name="arrow" />
          </Link>
        </div>

        <dl className="flex flex-col gap-3">
          {explanation && <Fact label="Forces et points de vigilance">{explanation}</Fact>}
          {lever && <Fact label="Levier pour gagner 5 points">{lever.message}</Fact>}
          {exposure && (
            <Fact label="Résilience aux chocs extérieurs (relative au panel)">
              {exposure.resilience !== null && <span className="font-semibold tabular-nums">{formatScore(exposure.resilience)} / 100</span>}
              {exposure.profile && <span className="text-ink-2"> — {exposure.profile}</span>}
              {exposure.worstLabel && (
                <span className="block text-caption text-ink-2">
                  Choc le plus coûteux : {exposure.worstLabel}
                  {exposure.worstLoss !== null && ` (${formatNumber(exposure.worstLoss, 1)} pts)`}
                </span>
              )}
            </Fact>
          )}
          {investment?.quadrant && <Fact label="Profil d'investissement">{investment.quadrant}</Fact>}
        </dl>

        <div>
          <p className="mb-2 text-caption font-medium text-ink-3">Recommandations ({recommendations.length})</p>
          {recommendations.length === 0 ? (
            <p className="text-small text-ink-3">{priority ? "Aucune recommandation de cette priorité." : "Aucun signal n'a déclenché de recommandation."}</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {recommendations.map((rec) => (
                <li key={rec.id ?? rec.title}>
                  <details className="group rounded-control border border-line bg-surface-2/50 transition-colors open:bg-surface-2">
                    <summary className="flex cursor-pointer list-none items-start gap-2 p-3 text-small">
                      <PriorityBadge priority={rec.priority} />
                      <span className="flex-1 font-medium text-ink">{rec.title}</span>
                      <Icon name="expand" className="size-4 shrink-0 text-ink-3 transition-transform group-open:rotate-90" />
                    </summary>
                    <div className="border-t border-line p-3">
                      <RecommendationCard recommendation={rec} />
                    </div>
                  </details>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </article>
  );
}

export function DecisionPage() {
  useDocumentTitle("Centre de décision");
  const [params, setParams] = useSearchParams();
  const { focusId, profile } = useGlobalSelection();
  const priority = params.get("priorite") ?? "";
  const { rows } = usePanel();
  const summary = useApiQuery(endpoints.analyticsSummary());
  const stress = summary.data?.stress_test;
  const navigate = useNavigate();

  const ordered = useMemo(() => {
    const list = filterByProfile(rows.data ?? [], profile);
    const order = (r: DashboardResponse) => readInvestment(r.analytics)?.priorityRank ?? r.rank?.position ?? 99;
    return [...list].sort((x, y) => {
      if (x.territory.territory_id === focusId) return -1;
      if (y.territory.territory_id === focusId) return 1;
      return order(x) - order(y);
    });
  }, [rows.data, profile, focusId]);

  const setPriority = (value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set("priorite", value);
    else next.delete("priorite");
    setParams(next);
  };

  return (
    <>
      <PageHeader
        title="Centre de décision"
        lead="Pour chaque territoire : ce qui va bien, ce qui fragilise, la fiabilité du score et les pistes à étudier en priorité. Aucune piste n'est une décision automatique."
        actions={
          <>
            <AnalyticsFictiveBadge />
            <Select label="Priorité des recommandations" value={priority} onChange={(event) => setPriority(event.target.value)} options={PRIORITY_OPTIONS} />
          </>
        }
      />
      <div className="flex flex-col gap-4">
        {(stress?.headline || stress?.measured_finding) && (
          <Notice title="Ce que montre le crash-test géopolitique">
            {stress.headline}
            {stress.measured_finding && <span className="mt-1 block text-ink-2">{stress.measured_finding}</span>}
          </Notice>
        )}
        {stress && ordered.length > 0 && (
          <ChartFrame
            title="Carte des risques : où chaque choc frapperait"
            subtitle="Variation du Pulse Score de chaque territoire dans les 7 scénarios du crash-test (pertes en corail, gains en teal), dans l'ordre des cartes ci-dessous. Cliquez sur une case pour comprendre le résultat."
            legend={<DivergingLegend maxAbs={maxAbsDelta(stress)} />}
            footnote={
              <>
                {STRESS_WARNING}{" "}
                <Link to="/crash-test" className="font-medium text-pulse-strong hover:underline">
                  Ouvrir le Crash Test géopolitique
                </Link>
              </>
            }
          >
            <StressMatrix
              compact
              stress={stress}
              scenarios={scenarioViews(stress)}
              territories={ordered.map((r) => ({ id: r.territory.territory_id, name: r.territory.territory_name }))}
              maxAbs={maxAbsDelta(stress)}
              focusId={focusId}
              onSelect={(t, sc) => navigate(`/crash-test?scenario=${encodeURIComponent(sc)}&t=${encodeURIComponent(t)}#consequences`)}
            />
          </ChartFrame>
        )}
        <p className="text-small text-ink-2">
          Territoires classés par priorité d'investissement (module d'analyse){focusId ? ", le territoire en focus en premier" : ""}.
        </p>
        <AsyncContent
          result={rows}
          loadingShape="list"
          isEmpty={(data) => data.length === 0}
          empty={{ title: "Aucun territoire disponible", message: "Le fichier de données ne contient aucun territoire." }}
        >
          {(data) =>
            ordered.length === 0 ? (
              <Notice title="Aucun territoire pour ce profil">Choisissez « Tous les profils » dans les filtres.</Notice>
            ) : (
              <>
                {ordered.map((row, index) => (
                  <DecisionCard key={row.territory.territory_id} row={row} priority={priority} focused={row.territory.territory_id === focusId} index={index} />
                ))}
                {data[0] && (
                  <p className="text-caption text-ink-3">
                    <SourceNote meta={data[0].meta} />
                  </p>
                )}
              </>
            )
          }
        </AsyncContent>
      </div>
    </>
  );
}
