import { useMemo } from "react";
import { Link, useSearchParams } from "react-router";

import { ChartFrame } from "../charts/ChartFrame";
import { GroupedBars } from "../charts/GroupedBars";
import { RadarChart } from "../charts/RadarChart";
import { RankTrack } from "../charts/RankTrack";
import { PriorityBadge } from "../components/data/PriorityBadge";
import { InfoTip } from "../components/ui/InfoTip";
import { STRESS_WARNING } from "../components/stress/StressParts";
import { signedPoints } from "../lib/stress";
import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { SourceNote } from "../components/data/SourceNote";
import { VintageNote } from "../components/data/VintageNote";
import { PageHeader } from "../components/layout/PageHeader";
import { AsyncContent } from "../components/states/AsyncContent";
import { EmptyState } from "../components/states/EmptyState";
import { AnimatedNumber } from "../components/ui/AnimatedNumber";
import { MissingValue } from "../components/ui/MissingValue";
import { Notice } from "../components/ui/Notice";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { componentRows, formatRankInterval, reliabilityNotice } from "../lib/analytics";
import { CATEGORICAL } from "../lib/colors";
import { cn } from "../lib/cn";
import { byPriority, compareInsights, componentExtremes, type CompareSubject } from "../lib/insights";
import { hypothesisShare, readExposure } from "../lib/engine";
import { formatNumber, formatRank, formatScore } from "../lib/format";
import { formatIndicatorValue, getIndicator, getScoreDimension, orderIndicatorKeys } from "../lib/indicatorCatalog";
import { endpoints } from "../services/endpoints";
import type { AnalyticsSummaryResponse, CompareResponse } from "../types/contracts";

/** 3 territoires au plus : au-delà, les couleurs ne se distinguent plus de façon fiable (palette validée). */
const STUDIO_MAX = 3;
const STUDIO_MIN = 2;

function parseIds(value: string | null): string[] {
  if (!value) return [];
  return [...new Set(value.split(",").map((id) => id.trim()).filter(Boolean))].slice(0, STUDIO_MAX);
}

function Cell({ value }: { value: string | null }) {
  return value === null ? <MissingValue /> : <span className="font-medium text-ink">{value}</span>;
}

function Swatch({ index }: { index: number }) {
  return <span className="inline-block size-3 shrink-0 rounded-full" style={{ backgroundColor: CATEGORICAL[index] }} aria-hidden="true" />;
}

function ScoreCards({ data }: { data: CompareResponse }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {data.territories.map((t, index) => {
        const a = t.analytics;
        const notice = reliabilityNotice(a);
        return (
          <div key={t.territory.territory_id} className="card lift animate-rise p-4" style={{ animationDelay: `${index * 80}ms`, boxShadow: `inset 0 3px 0 ${CATEGORICAL[index]}` }}>
            <p className="flex items-center gap-2 text-small font-semibold text-ink">
              <Swatch index={index} />
              {t.territory.territory_name}
            </p>
            {a?.typology && <p className="text-caption text-ink-3">{a.typology}</p>}
            <p className="mt-2 flex items-baseline gap-1">
              <span className="text-display font-semibold text-ink">
                {a?.pulse_score === null || a?.pulse_score === undefined ? "—" : <AnimatedNumber value={a.pulse_score} format={(n) => formatNumber(n, 1) ?? ""} />}
              </span>
              <span className="text-small text-ink-3">/ 100</span>
            </p>
            {a?.rank && (
              <p className="text-small text-ink-2">
                {formatRank(a.rank)} {formatRankInterval(a.rank_interval) && <span className="text-ink-3">· {formatRankInterval(a.rank_interval)}</span>}
              </p>
            )}
            {notice && <p className="mt-1 text-caption text-fictive-text">⚠ {notice}</p>}
          </div>
        );
      })}
    </div>
  );
}

function subjectsOf(data: CompareResponse): CompareSubject[] {
  return data.territories.map((t) => ({ id: t.territory.territory_id, name: t.territory.territory_name, analytics: t.analytics }));
}

/** Pulse Scores côte à côte, avec leurs intervalles de rang et un diagnostic de robustesse. */
function ScoreComparison({ data, summary }: { data: CompareResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const insights = compareInsights(subjectsOf(data), summary?.methodology?.weights);
  const total = data.meta.panel_size;
  return (
    <Panel
      title="Pulse Scores comparés"
      description={
        insights.scoreGap ? (
          <>
            <strong className="font-semibold text-ink">{formatNumber(insights.scoreGap.gap, 1)} points</strong> séparent {insights.scoreGap.leader} de {insights.scoreGap.laggard}.{" "}
            {insights.ranksOverlap
              ? "Leurs intervalles de rang se recouvrent : selon les poids retenus, l'ordre de certains territoires peut s'inverser."
              : "Leurs intervalles de rang ne se recouvrent pas : l'ordre reste le même quels que soient les poids testés."}
          </>
        ) : (
          "Score non disponible pour au moins un territoire."
        )
      }
      actions={
        <InfoTip label="Comment lire les intervalles de rang">
          Le moteur recalcule le classement en faisant varier les poids des composantes. La bande violette montre tous les rangs que le territoire peut occuper ; le point, son rang avec les poids officiels.
        </InfoTip>
      }
      delay={1}
    >
      <ul className="flex flex-col gap-5">
        {data.territories.map((t, i) => {
          const a = t.analytics;
          const score = a?.pulse_score ?? null;
          return (
            <li key={t.territory.territory_id} className="grid items-center gap-x-4 gap-y-2 sm:grid-cols-[minmax(0,11rem)_minmax(0,1fr)_minmax(0,12rem)]">
              <p className="flex items-center gap-2 text-small font-medium text-ink">
                <Swatch index={i} /> {t.territory.territory_name}
              </p>
              <div className="flex items-center gap-3">
                <div className="h-3 flex-1 overflow-hidden rounded-full bg-surface-3" title={score === null ? "Score non disponible" : `${formatScore(score)} / 100`}>
                  {score !== null && <div className="bar-grow h-full rounded-full" style={{ width: `${score}%`, backgroundColor: CATEGORICAL[i], animationDelay: `${i * 90}ms` }} />}
                </div>
                <span className="w-12 text-right text-small font-semibold text-ink tabular-nums">{score === null ? "—" : formatScore(score)}</span>
              </div>
              {a?.rank && a.rank_interval && a.rank_interval.length === 2 ? (
                <div title={formatRankInterval(a.rank_interval) ?? undefined}>
                  <p className="mb-1 text-caption text-ink-2">
                    {formatRank(a.rank)} sur {total}
                  </p>
                  <RankTrack position={a.rank} interval={a.rank_interval} total={total} />
                </div>
              ) : (
                <span className="text-caption text-ink-3">Rang non disponible</span>
              )}
            </li>
          );
        })}
      </ul>
    </Panel>
  );
}

/** Écarts sur chaque composante mesurée partout, sur l'échelle 0–100 (un point par territoire). */
function ComponentGaps({ data, summary }: { data: CompareResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const insights = compareInsights(subjectsOf(data), summary?.methodology?.weights);
  return (
    <Panel
      title="Où les territoires diffèrent"
      description="Composantes mesurées pour tous les territoires comparés, de l'écart le plus fort au plus faible. Chaque point est le score de la composante, sur 100."
      actions={
        <InfoTip label="Pourquoi certaines composantes manquent">
          Une composante non mesurée pour l'un des territoires n'est pas comparée : la remplacer par zéro inventerait un écart. Elle est listée sous le graphique.
        </InfoTip>
      }
      footnote={insights.notComparable.length > 0 ? `Non comparées (non mesurées pour au moins un territoire) : ${insights.notComparable.join(", ")}.` : undefined}
      delay={2}
    >
      {insights.componentGaps.length === 0 ? (
        <EmptyState title="Aucune composante comparable" message="Aucune composante n'est mesurée pour tous les territoires sélectionnés." />
      ) : (
        <ul className="flex flex-col gap-5">
          {insights.componentGaps.map((gap) => {
            const values = gap.values.filter((v): v is number => v !== null);
            const min = Math.min(...values);
            const max = Math.max(...values);
            return (
              <li key={gap.key}>
                <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
                  <p className="text-small font-medium text-ink">{gap.label}</p>
                  <p className="text-caption text-ink-2">
                    Écart <span className="font-semibold text-ink tabular-nums">{formatNumber(gap.gap, 1)} pts</span> · en tête : {gap.leader}
                  </p>
                </div>
                <div className="relative h-6" role="img" aria-label={`${gap.label} : ${data.territories.map((t, i) => `${t.territory.territory_name} ${formatScore(gap.values[i])}`).join(", ")}`}>
                  <div className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-surface-3" />
                  <div className="bar-grow absolute top-1/2 h-1 -translate-y-1/2 rounded-full bg-line-strong" style={{ left: `${min}%`, width: `${max - min}%` }} />
                  {gap.values.map((value, i) =>
                    value === null ? null : (
                      <span
                        key={i}
                        title={`${data.territories[i]?.territory.territory_name} : ${formatScore(value)} / 100`}
                        className="absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-paper transition-transform duration-200 hover:scale-125"
                        style={{ left: `${value}%`, backgroundColor: CATEGORICAL[i] }}
                      />
                    ),
                  )}
                </div>
                <div className="flex justify-between text-[10px] text-ink-3">
                  <span>0</span>
                  <span>100</span>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </Panel>
  );
}

/** Pour chaque territoire : composante la plus forte et la plus faible, choc le plus coûteux, piste prioritaire. */
function StrengthsGrid({ data, summary }: { data: CompareResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const weights = summary?.methodology?.weights;
  return (
    <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
      {data.territories.map((t, i) => {
        const a = t.analytics;
        const extremes = componentExtremes(a?.scores, weights);
        const exposure = readExposure(a);
        const top = a ? byPriority(a.recommendations)[0] : undefined;
        return (
          <article key={t.territory.territory_id} className="card lift animate-rise flex flex-col gap-3 p-4" style={{ animationDelay: `${(i + 3) * 70}ms`, boxShadow: `inset 0 3px 0 ${CATEGORICAL[i]}` }}>
            <h3 className="flex items-center gap-2 text-small font-semibold text-ink">
              <Swatch index={i} /> {t.territory.territory_name}
            </h3>
            {extremes ? (
              <dl className="grid grid-cols-2 gap-2 text-small">
                <div>
                  <dt className="text-caption text-good">Force</dt>
                  <dd className="text-ink">{extremes.strongest.label}</dd>
                  <dd className="text-caption text-ink-2 tabular-nums">{formatScore(extremes.strongest.score)} / 100</dd>
                </div>
                <div>
                  <dt className="text-caption text-critical">Vigilance</dt>
                  <dd className="text-ink">{extremes.weakest.label}</dd>
                  <dd className="text-caption text-ink-2 tabular-nums">{formatScore(extremes.weakest.score)} / 100</dd>
                </div>
              </dl>
            ) : (
              <p className="text-caption text-ink-2">Moins de deux composantes mesurées : pas de force ni de vigilance identifiables.</p>
            )}
            {exposure?.worstLabel && (
              <p className="text-caption text-ink-2">
                Choc le plus coûteux : <span className="text-ink">{exposure.worstLabel}</span>
                {exposure.worstLoss !== null && <span className="tabular-nums"> ({formatNumber(exposure.worstLoss, 1)} pts)</span>}
              </p>
            )}
            {top && (
              <div className="mt-auto border-t border-line pt-3">
                <div className="mb-1">
                  <PriorityBadge priority={top.priority} />
                </div>
                <p className="text-caption text-ink">{top.title}</p>
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}

function ExposureRadar({ data, summary }: { data: CompareResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const stress = summary?.stress_test;
  const exposures = data.territories.map((t) => readExposure(t.analytics));
  if (exposures.every((e) => e === null)) {
    return <Notice title="Crash-test indisponible">Le module d'analyse n'a pas fourni de crash-test pour ces territoires.</Notice>;
  }
  const present = new Set(exposures.flatMap((e) => Object.keys(e?.losses ?? {})));
  const keys = (stress ? Object.keys(stress.scenarios) : [...present]).filter((key) => present.has(key));
  // Scénarios favorables (gains) : calculés par le moteur, présentés à part (le radar ne montre que des pertes).
  const favourable = Object.entries(stress?.scenarios ?? {}).filter(([, s]) => s.positive);
  const axes = keys.map((key) => ({ key, label: stress?.scenarios[key]?.label ?? key }));
  const series = data.territories.map((t, i) => ({
    id: t.territory.territory_id,
    name: t.territory.territory_name,
    color: CATEGORICAL[i] ?? CATEGORICAL[0],
    values: keys.map((key) => {
      const loss = exposures[i]?.losses[key];
      return loss === undefined ? null : Math.abs(loss);
    }),
  }));
  const max = Math.max(1, ...series.flatMap((s) => s.values.filter((v): v is number => v !== null)));
  const share = hypothesisShare(stress);
  return (
    <ChartFrame
      title="Exposition aux chocs extérieurs"
      subtitle="Points de Pulse Score perdus dans chaque scénario de crise (crash-test du module d'analyse). Plus la forme est grande, plus le territoire est exposé. Le scénario favorable figure sous le graphique."
      legend={data.territories.map((t, i) => (
        <span key={t.territory.territory_id} className="flex items-center gap-1.5">
          <Swatch index={i} /> {t.territory.territory_name}
        </span>
      ))}
      footnote={
        <>
          {share && <strong className="font-medium text-fictive-text">{share.hypotheses} canaux sur {share.total} reposent sur des hypothèses d'analyste. </strong>}
          {stress?.method}
          {` ${STRESS_WARNING} `}
          <Link to={`/crash-test?t=${encodeURIComponent(data.territories[0]?.territory.territory_id ?? "")}`} className="font-medium text-pulse-strong hover:underline">
            Analyse complète dans le Crash Test géopolitique
          </Link>
        </>
      }
      csv={{ headers: ["Scénario", ...series.map((s) => s.name)], rows: axes.map((axis, i) => [axis.label, ...series.map((s) => s.values[i] ?? null)]) }}
      delay={1}
    >
      <RadarChart axes={axes} series={series} max={Math.ceil(max)} unit="pts perdus" />
      {favourable.map(([key, scenario]) => (
        <div key={key} className="mt-4 rounded-control border border-pulse/40 bg-pulse-wash/40 p-3">
          <p className="text-caption font-medium text-pulse-strong">Scénario favorable : {scenario.label}</p>
          <ul className="mt-1 flex flex-wrap gap-x-5 gap-y-1">
            {data.territories.map((t, i) => {
              const row = scenario.territories.find((r) => r.territory_id === t.territory.territory_id);
              return (
                <li key={t.territory.territory_id} className="flex items-center gap-1.5 text-small">
                  <Swatch index={i} />
                  <span className="text-ink">{t.territory.territory_name}</span>
                  <span className="font-semibold text-pulse-strong tabular-nums">{row ? signedPoints(row.delta) : "non calculé"}</span>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </ChartFrame>
  );
}

function ComponentProfile({ data, summary }: { data: CompareResponse; summary: AnalyticsSummaryResponse | undefined }) {
  const weights = summary?.methodology?.weights ?? null;
  const first = data.territories[0]?.analytics;
  const rows = componentRows(first?.scores ?? {}, weights);
  const measured = rows.filter((row) => data.territories.every((t) => (t.analytics?.scores[row.key] ?? null) !== null));
  const unmeasured = rows.filter((row) => !measured.includes(row));
  const series = data.territories.map((t, i) => ({
    id: t.territory.territory_id,
    name: t.territory.territory_name,
    color: CATEGORICAL[i] ?? CATEGORICAL[0],
    values: (measured.length >= 3 ? measured : rows).map((row) => t.analytics?.scores[row.key] ?? null),
  }));

  return (
    <ChartFrame
      title="Profil sur les composantes du Pulse Score"
      subtitle={
        measured.length >= 3
          ? "Score de chaque composante mesurée, sur 100."
          : `Radar indisponible : ${measured.length} composante${measured.length > 1 ? "s" : ""} sur ${rows.length} mesurée${measured.length > 1 ? "s" : ""} pour ces territoires. Un radar demande au moins 3 axes mesurés ; les barres ci-dessous comparent les composantes disponibles.`
      }
      legend={data.territories.map((t, i) => (
        <span key={t.territory.territory_id} className="flex items-center gap-1.5">
          <Swatch index={i} /> {t.territory.territory_name}
        </span>
      ))}
      footnote={unmeasured.length > 0 ? `Non mesurées : ${unmeasured.map((r) => r.label).join(", ")}.` : undefined}
      csv={{ headers: ["Composante", ...series.map((s) => s.name)], rows: rows.map((row) => [row.label, ...data.territories.map((t) => t.analytics?.scores[row.key] ?? null)]) }}
      delay={2}
    >
      {measured.length >= 3 ? (
        <RadarChart axes={measured.map((r) => ({ key: r.key, label: r.label }))} series={series} max={100} unit="sur 100" />
      ) : (
        <GroupedBars categories={rows.map((r) => getScoreDimension(r.key).label)} series={series} max={100} unit="sur 100" />
      )}
    </ChartFrame>
  );
}

function CompareTable({ data }: { data: CompareResponse }) {
  const keys = orderIndicatorKeys(data.territories.flatMap((t) => Object.keys(t.indicators)));
  return (
    <Table caption={`Comparaison de ${data.territories.length} territoires, ${data.year ?? ""}`}>
      <thead>
        <tr>
          <Th>Indicateur</Th>
          {data.territories.map((t, i) => (
            <Th key={t.territory.territory_id} numeric>
              <span className="inline-flex items-center gap-1.5">
                <Swatch index={i} />
                {t.territory.territory_name}
              </span>
            </Th>
          ))}
        </tr>
      </thead>
      <tbody>
        <tr className="bg-pulse-wash">
          <Td>
            <span className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-ink">Pulse Score</span>
              <AnalyticsFictiveBadge />
            </span>
            <div className="text-caption text-ink-3">sur 100, relatif au panel de {data.meta.panel_size} territoires</div>
          </Td>
          {data.territories.map((t) => (
            <Td key={t.territory.territory_id} numeric>
              <Cell value={formatScore(t.analytics?.pulse_score)} />
            </Td>
          ))}
        </tr>
        {keys.map((key) => {
          const indicator = getIndicator(key);
          return (
            <tr key={key}>
              <Td>
                <span className="font-medium text-ink">{indicator.label}</span>
                {indicator.unit && <div className="text-caption text-ink-3">en {indicator.unit}</div>}
              </Td>
              {data.territories.map((t) => (
                <Td key={t.territory.territory_id} numeric>
                  <Cell value={formatIndicatorValue(key, t.indicators[key])} />
                  <VintageNote onlyIfNotable className="block text-caption" value={t.indicators[key]} indicatorYear={t.indicator_years[key]} referenceYear={t.territory.year} />
                </Td>
              ))}
            </tr>
          );
        })}
      </tbody>
    </Table>
  );
}

export function ComparePage() {
  useDocumentTitle("Studio de comparaison");
  const [params, setParams] = useSearchParams();
  const territories = useApiQuery(endpoints.territories());
  const summary = useApiQuery(endpoints.analyticsSummary());
  const items = useMemo(() => territories.data?.items ?? [], [territories.data]);
  const explicit = parseIds(params.get("ids"));
  // Sans sélection, on propose le territoire en focus et un second territoire.
  const focus = params.get("t");
  const fallback = [focus, ...items.map((t) => t.territory_id)].filter((id, i, all): id is string => !!id && all.indexOf(id) === i).slice(0, 2);
  const selected = params.has("ids") ? explicit : fallback;
  const ready = selected.length >= STUDIO_MIN;
  const comparison = useApiQuery(ready ? endpoints.compare(selected) : null);

  const setSelection = (ids: string[]) => {
    const next = new URLSearchParams(params);
    next.set("ids", ids.join(","));
    setParams(next);
  };
  const toggle = (id: string) => setSelection(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);

  return (
    <>
      <PageHeader
        title="Studio de comparaison"
        lead="Comparer deux ou trois territoires sur le score, ses composantes, l'exposition aux chocs et les indicateurs sources."
      />
      <div className="flex flex-col gap-5">
        <Panel title="Territoires comparés" description={`Choisissez ${STUDIO_MIN} ou ${STUDIO_MAX} territoires. Chacun garde sa couleur sur tous les graphiques.`}>
          <AsyncContent result={territories} loadingShape="list" isEmpty={(d) => d.items.length === 0} empty={{ title: "Aucun territoire disponible" }}>
            {(data) => (
              <div className="flex flex-wrap gap-2" role="group" aria-label="Territoires à comparer">
                {data.items.map((t) => {
                  const index = selected.indexOf(t.territory_id);
                  const active = index >= 0;
                  const disabled = !active && selected.length >= STUDIO_MAX;
                  return (
                    <button
                      key={t.territory_id}
                      type="button"
                      aria-pressed={active}
                      disabled={disabled}
                      onClick={() => toggle(t.territory_id)}
                      className={cn(
                        "inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-small transition-all duration-200 disabled:cursor-not-allowed disabled:opacity-40",
                        active ? "border-line-strong bg-surface-3 text-ink" : "border-line text-ink-2 hover:border-line-strong hover:text-ink",
                      )}
                    >
                      {active ? <Swatch index={index} /> : <span className="size-3 rounded-full border border-line-strong" aria-hidden="true" />}
                      {t.territory_name}
                    </button>
                  );
                })}
              </div>
            )}
          </AsyncContent>
        </Panel>

        <AsyncContent
          result={comparison}
          loadingShape="tiles"
          idle={<EmptyState title="Choisissez au moins deux territoires" message="Cliquez sur les territoires à comparer ci-dessus." />}
        >
          {(data) => (
            <div className="flex flex-col gap-5">
              <ScoreCards data={data} />
              <div className="grid items-start gap-5 xl:grid-cols-2">
                <ScoreComparison data={data} summary={summary.data} />
                <ComponentGaps data={data} summary={summary.data} />
              </div>
              <section aria-label="Forces et points de vigilance" className="flex flex-col gap-3">
                <h2 className="flex items-center gap-2 text-lead font-semibold text-ink">
                  Forces et points de vigilance
                  <InfoTip label="D'où viennent ces éléments">
                    Composantes mesurées de score le plus haut et le plus bas, choc le plus coûteux du crash-test et recommandation la plus prioritaire : tout vient du module d'analyse.
                  </InfoTip>
                </h2>
                <StrengthsGrid data={data} summary={summary.data} />
              </section>
              <div className="grid items-start gap-5 xl:grid-cols-2">
                <ExposureRadar data={data} summary={summary.data} />
                <ComponentProfile data={data} summary={summary.data} />
              </div>
              <Panel title="Indicateurs sources" description="Valeurs publiées, chacune avec son unité et son année quand elle diffère de l'année de référence." footnote={<SourceNote meta={data.meta} />} delay={3}>
                <CompareTable data={data} />
              </Panel>
            </div>
          )}
        </AsyncContent>
      </div>
    </>
  );
}
