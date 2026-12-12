import { useCallback, useEffect, useMemo } from "react";
import { useNavigate, useSearchParams } from "react-router";

import { ChartFrame } from "../charts/ChartFrame";
import { DivergingBars } from "../charts/DivergingBars";
import { CalibrationBadge, ExposureMatrix, HYPOTHESIS_HATCH } from "../charts/ExposureMatrix";
import { ProfileQuadrant, ResilienceBars } from "../charts/Resilience";
import { DivergingLegend, StressMatrix } from "../charts/StressMatrix";
import { PageHeader } from "../components/layout/PageHeader";
import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { useMapLayer } from "../components/stress/MapLayerPicker";
import { indicatorInIndex } from "../lib/mapLayers";
import { ChannelPanel, ConsequencePanel, ScenarioCard, StressWarning, STRESS_WARNING } from "../components/stress/StressParts";
import { EmptyState } from "../components/states/EmptyState";
import { LoadingState } from "../components/states/LoadingState";
import { TerritoryExplorer } from "../components/territory/TerritoryExplorer";
import { InfoTip } from "../components/ui/InfoTip";
import { KpiCard } from "../components/ui/KpiCard";
import { Notice } from "../components/ui/Notice";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { useGlobalSelection } from "../context/GlobalSelection";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { usePanel } from "../hooks/usePanel";
import { cn } from "../lib/cn";
import { expColor } from "../lib/colors";
import { formatDate, formatNumber } from "../lib/format";
import { channelCounts, maxAbsDelta, resilienceRanking, scenarioViews, shockedIndicators, signedPoints, vulnerabilityExtremes } from "../lib/stress";
import { endpoints } from "../services/endpoints";
import type { AnalyticsSummaryResponse, DashboardResponse, StressTest } from "../types/contracts";

const SECTIONS = [
  { id: "vue-globale", label: "Vue globale" },
  { id: "scenarios", label: "Scénarios" },
  { id: "comparateur", label: "Comparateur" },
  { id: "matrices", label: "Matrices" },
  { id: "carte-risques", label: "Carte" },
  { id: "resilience", label: "Résilience" },
  { id: "canaux", label: "Canaux" },
] as const;

function scrollToId(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
}

/** Synthèse écrite à partir des seuls résultats du moteur (aucun nouvel indicateur calculé). */
function RegionalSynthesis({ stress, rows }: { stress: StressTest; rows: DashboardResponse[] }) {
  const views = scenarioViews(stress);
  const crises = views.filter((v) => !v.positive);
  const worst = [...crises].sort((a, b) => a.min - b.min)[0];
  const worstRow = worst?.rows[0];
  const favourable = views.filter((v) => v.positive);
  const flagged = rows.filter((r) => r.analytics?.recommendations.some((rec) => rec.id === "external_exposure")).map((r) => r.territory.territory_name);
  const profiles = new Map<string, string[]>();
  for (const entry of resilienceRanking(stress)) profiles.set(entry.profile, [...(profiles.get(entry.profile) ?? []), entry.name]);
  return (
    <ul className="flex flex-col gap-2 text-small text-ink">
      {worst && worstRow && (
        <li>
          <span className="text-ink-3">Choc le plus lourd : </span>« {worst.label} », jusqu'à <strong className="font-semibold text-critical-text">{signedPoints(worstRow.delta)}</strong> pour {worstRow.territory_name} ;{" "}
          {worst.rows.filter((r) => r.delta < 0).length} territoires sur {worst.rows.length} y perdent des points.
        </li>
      )}
      {favourable.map((v) => (
        <li key={v.key}>
          <span className="text-ink-3">Scénario favorable : </span>« {v.label} », gains de <strong className="font-semibold text-pulse-strong">{signedPoints(v.min)}</strong> à{" "}
          <strong className="font-semibold text-pulse-strong">{signedPoints(v.max)}</strong> selon le territoire.
        </li>
      ))}
      {flagged.length > 0 && (
        <li>
          <span className="text-ink-3">Recommandation du moteur « Réduire la dépendance aux chocs extérieurs » : </span>
          {flagged.join(", ")}.
        </li>
      )}
      <li>
        <span className="text-ink-3">Profils du moteur : </span>
        {[...profiles.entries()].map(([profile, names]) => `${profile} (${names.join(", ")})`).join(" ; ")}.
      </li>
    </ul>
  );
}

function SectionTitle({ id, title, lead, tip }: { id: string; title: string; lead: string; tip?: string }) {
  return (
    <div id={id} className="section-anchor flex flex-col gap-1">
      <h2 className="flex items-center gap-2 text-title font-semibold text-ink">
        {title}
        {tip && <InfoTip label={`À propos : ${title}`}>{tip}</InfoTip>}
      </h2>
      <p className="max-w-[80ch] text-small text-ink-2">{lead}</p>
    </div>
  );
}

function CrashTestContent({ stress, summary, rows }: { stress: StressTest; summary: AnalyticsSummaryResponse; rows: DashboardResponse[] }) {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const { focusId, profile } = useGlobalSelection();
  const views = useMemo(() => scenarioViews(stress), [stress]);
  const maxAbs = useMemo(() => maxAbsDelta(stress), [stress]);
  const extremes = vulnerabilityExtremes(stress);
  const counts = channelCounts(stress);
  const ranking = resilienceRanking(stress);
  const inert = shockedIndicators(stress).inert;
  const indicators = summary.methodology?.indicators;

  const scenarioKey = views.some((v) => v.key === params.get("scenario")) ? (params.get("scenario") as string) : (views.find((v) => !v.positive)?.key ?? views[0]?.key ?? "");
  const scenario = views.find((v) => v.key === scenarioKey);
  const territoryId = focusId && stress.territories[focusId] ? focusId : (extremes?.mostVulnerable.id ?? Object.keys(stress.territories)[0] ?? "");
  const territories = useMemo(
    () => [...ranking].sort((a, b) => a.meanLoss - b.meanLoss).map((r) => ({ id: r.id, name: r.name })),
    [ranking],
  );

  const select = useCallback(
    (next: { scenario?: string; territory?: string }, scrollTo?: string) => {
      const p = new URLSearchParams(params);
      if (next.scenario) p.set("scenario", next.scenario);
      if (next.territory) p.set("t", next.territory);
      p.delete("territoire");
      setParams(p);
      if (scrollTo) window.setTimeout(() => scrollToId(scrollTo), 30);
    },
    [params, setParams],
  );

  // Carte : couche « perte » ou « gain » qui suit le scénario choisi.
  const map = useMapLayer(stress, rows, { kind: scenario?.positive ? "gain" : "loss", scenario: scenarioKey }, indicatorInIndex(summary, "night_lights"));
  const { setChoice } = map;
  useEffect(() => {
    if (scenario) setChoice({ scenario: scenario.key, kind: scenario.positive ? "gain" : "loss" });
  }, [scenario?.key]);

  // Lien direct vers une section (#consequences depuis l'Explorer ou le Centre de décision).
  useEffect(() => {
    const hash = window.location.hash.slice(1);
    if (hash) window.setTimeout(() => scrollToId(hash), 250);
  }, []);

  const geo = useApiQuery(endpoints.geoTerritories());
  const rankingQuery = useApiQuery(endpoints.ranking());
  const pulseById = new Map(rows.map((r) => [r.territory.territory_id, r.analytics?.pulse_score ?? null]));
  const sheetHref = (id: string) => {
    const p = new URLSearchParams({ t: id });
    if (profile) p.set("profil", profile);
    return `/territoires/${encodeURIComponent(id)}?${p.toString()}`;
  };

  return (
    <div className="flex flex-col gap-8">
      <StressWarning />

      <nav aria-label="Sections du crash-test" className="sticky top-16 z-10 -mx-1 overflow-x-auto border-b border-line bg-paper/85 px-1 py-2 backdrop-blur-md">
        <ul className="flex gap-1">
          {SECTIONS.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`} className="block rounded-full px-3 py-1 text-small whitespace-nowrap text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink">
                {s.label}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      {/* A. Vue globale */}
      <section className="flex flex-col gap-4">
        <SectionTitle id="vue-globale" title="Vue globale des risques" lead="Ce que le crash-test du module d'analyse dit de la région, en une lecture." />
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard
            label="Scénarios simulés"
            value={views.length}
            format={(n) => formatNumber(n, 0) ?? ""}
            hint={`${views.filter((v) => !v.positive).length} de crise · ${views.filter((v) => v.positive).length} favorable`}
          />
          {extremes && (
            <KpiCard
              label="Territoire le plus vulnérable"
              value={extremes.mostVulnerable.meanLoss}
              format={(n) => signedPoints(n).replace(" pts", "")}
              suffix="pts en moyenne"
              hint={`${extremes.mostVulnerable.name} · ${extremes.mostVulnerable.profile}`}
              delay={1}
            />
          )}
          {extremes && (
            <KpiCard
              label="Territoire le plus résilient"
              value={extremes.mostResilient.resilience}
              format={(n) => formatNumber(n, 0) ?? ""}
              suffix="/ 100"
              hint={`${extremes.mostResilient.name} · perte moyenne ${signedPoints(extremes.mostResilient.meanLoss)}`}
              delay={2}
            />
          )}
          <KpiCard
            label="Canaux de transmission"
            value={counts.measured + counts.proxy}
            format={(n) => formatNumber(n, 0) ?? ""}
            suffix={`mesuré${counts.measured + counts.proxy > 1 ? "s" : ""} sur ${counts.total}`}
            hint={`${counts.proxy} proxy · ${counts.hypothesis} hypothèse${counts.hypothesis > 1 ? "s" : ""} d'analyste`}
            delay={3}
          />
        </div>
        {(stress.headline || stress.measured_finding) && (
          <Notice tone="caution" title="Constat du module d'analyse">
            {stress.headline}
            {stress.measured_finding && <span className="mt-1 block text-ink-2">{stress.measured_finding}</span>}
          </Notice>
        )}
        <Panel title="Synthèse des risques régionaux" actions={<AnalyticsFictiveBadge />}>
          <RegionalSynthesis stress={stress} rows={rows} />
        </Panel>
      </section>

      {/* B. Scénarios */}
      <section className="flex flex-col gap-4">
        <SectionTitle
          id="scenarios"
          title="Les scénarios géopolitiques"
          lead={`${views.length} scénarios du moteur, dont ${views.filter((v) => v.positive).length} favorable. Chaque choc s'applique à des canaux économiques ; cliquez sur un scénario pour voir ses conséquences.`}
        />
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {views.map((view, index) => (
            <ScenarioCard key={view.key} view={view} index={index} selected={view.key === scenarioKey} onSelect={() => select({ scenario: view.key }, "comparateur")} />
          ))}
        </div>
      </section>

      {/* C. Comparateur + conséquences */}
      <section className="flex flex-col gap-4">
        <SectionTitle
          id="comparateur"
          title="Comparateur de scénarios"
          lead="Choisissez un scénario : les 8 territoires se réordonnent selon la variation de leur Pulse Score. Toutes les barres partagent la même échelle, pour comparer d'un scénario à l'autre."
        />
        <div role="radiogroup" aria-label="Scénario affiché" className="flex flex-wrap gap-2">
          {views.map((view) => {
            const active = view.key === scenarioKey;
            return (
              <button
                key={view.key}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => select({ scenario: view.key })}
                className={cn(
                  "rounded-full border px-3 py-1.5 text-small transition-all active:scale-[0.98]",
                  active
                    ? view.positive
                      ? "border-pulse bg-pulse-wash font-medium text-pulse-strong"
                      : "border-critical/70 bg-critical-wash font-medium text-critical-text"
                    : "border-line text-ink-2 hover:border-line-strong hover:text-ink",
                )}
              >
                {view.positive ? "▲ " : "▼ "}
                {view.label}
              </button>
            );
          })}
        </div>
        <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
          {scenario && (
            <ChartFrame
              title={scenario.positive ? `Gains de Pulse Score : ${scenario.label}` : `Pertes de Pulse Score : ${scenario.label}`}
              subtitle={`${scenario.story} Score avant → après et rang avant → après sous chaque territoire ; cliquez pour le détail.`}
              footnote={`${STRESS_WARNING} Variations recalculées par le module d'analyse (Personne 2). Rangs après choc : tous les territoires subissent le scénario en même temps.`}
              csv={{
                headers: ["Territoire", "Pulse Score avant", "Pulse Score après", "Variation (pts)", "Rang avant", "Rang après", "Canal principal"],
                rows: scenario.rows.map((r) => [r.territory_name, r.tpi_before, r.tpi_after, r.delta, r.rank_before, r.rank_after, r.main_channel ? (stress.channels[r.main_channel]?.label ?? r.main_channel) : null]),
              }}
            >
              <DivergingBars
                ariaLabel={`Variation du Pulse Score par territoire, scénario ${scenario.label}`}
                maxAbs={maxAbs}
                showScores
                selectedId={territoryId}
                focusId={focusId}
                onSelect={(id) => select({ territory: id }, window.innerWidth < 1280 ? "consequences" : undefined)}
                rows={scenario.rows.map((r) => ({
                  id: r.territory_id,
                  label: r.territory_name,
                  value: r.delta,
                  before: r.tpi_before,
                  after: r.tpi_after,
                  rankBefore: r.rank_before,
                  rankAfter: r.rank_after,
                  tip: r.main_channel ? <p className="text-caption text-ink-2">Canal principal : {stress.channels[r.main_channel]?.label ?? r.main_channel}</p> : undefined,
                }))}
              />
              <details className="mt-4 text-small">
                <summary className="cursor-pointer text-ink-2 hover:text-ink">Tableau des résultats</summary>
                <div className="mt-2">
                  <Table caption={`Résultats du scénario ${scenario.label}`}>
                    <thead>
                      <tr>
                        <Th>Territoire</Th>
                        <Th numeric>Avant</Th>
                        <Th numeric>Après</Th>
                        <Th numeric>Variation</Th>
                        <Th numeric>Rang</Th>
                        <Th>Canal principal</Th>
                      </tr>
                    </thead>
                    <tbody>
                      {scenario.rows.map((r) => (
                        <tr key={r.territory_id}>
                          <Td>{r.territory_name}</Td>
                          <Td numeric>{formatNumber(r.tpi_before, 1)}</Td>
                          <Td numeric>{formatNumber(r.tpi_after, 1)}</Td>
                          <Td numeric>{signedPoints(r.delta)}</Td>
                          <Td numeric>
                            {r.rank_before} → {r.rank_after}
                          </Td>
                          <Td>{r.main_channel ? (stress.channels[r.main_channel]?.label ?? r.main_channel) : "—"}</Td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                </div>
              </details>
            </ChartFrame>
          )}
          <section id="consequences" className="card section-anchor p-5 xl:sticky xl:top-32" aria-label="Conséquences détaillées">
            {scenario && territoryId ? (
              <ConsequencePanel stress={stress} scenarioKey={scenario.key} territoryId={territoryId} indicators={indicators} sheetHref={sheetHref(territoryId)} />
            ) : (
              <p className="text-small text-ink-2">Choisissez un scénario et un territoire.</p>
            )}
          </section>
        </div>
      </section>

      {/* D. Matrices */}
      <section className="flex flex-col gap-4">
        <SectionTitle
          id="matrices"
          title="Matrices de vulnérabilité"
          lead="Où les chocs frappent, et par quels canaux. Territoires classés de la plus forte perte moyenne à la plus faible."
          tip="La couleur résume, le chiffre dans chaque case fait foi. Une variation de 0 est un résultat calculé (aucun choc ressenti), pas une donnée manquante."
        />
        <ChartFrame
          title="Territoires × scénarios"
          subtitle="Variation du Pulse Score dans chaque scénario. Cliquez sur une case pour ses conséquences détaillées."
          legend={<DivergingLegend maxAbs={maxAbs} />}
          footnote={STRESS_WARNING}
          csv={{
            headers: ["Territoire", ...views.map((v) => `${v.label}${v.positive ? " (favorable)" : ""}`)],
            rows: territories.map((t) => [t.name, ...views.map((v) => v.rows.find((r) => r.territory_id === t.id)?.delta ?? null)]),
          }}
        >
          <StressMatrix
            stress={stress}
            scenarios={views}
            territories={territories}
            maxAbs={maxAbs}
            focusId={focusId}
            selected={{ territoryId, scenarioKey }}
            onSelect={(t, s) => select({ territory: t, scenario: s }, "consequences")}
          />
        </ChartFrame>
        <ChartFrame
          title="Territoires × canaux d'exposition"
          subtitle="Dépendance de chaque territoire aux 6 canaux par lesquels les chocs se transmettent, de 0 (aucune) à 1 (très forte)."
          legend={
            <div className="flex flex-wrap items-center gap-3 text-caption text-ink-2">
              <span className="flex items-center gap-0.5">
                {[0, 1, 2, 3, 4].map((s) => (
                  <span key={s} className="h-2.5 w-7 rounded-sm" style={{ backgroundColor: expColor(s) }} />
                ))}
              </span>
              <span className="tabular-nums text-ink-3">0 → 1</span>
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-7 rounded-sm" style={{ backgroundColor: expColor(2), backgroundImage: HYPOTHESIS_HATCH }} /> hachures : hypothèse d'analyste
              </span>
              <CalibrationBadge kind="measured" short /> mesuré
              <CalibrationBadge kind="proxy" short /> proxy mesuré
              <CalibrationBadge kind="hypothesis" short /> hypothèse
            </div>
          }
          footnote={`${counts.hypothesis} canaux sur ${counts.total} reposent sur des valeurs d'analyste, à calibrer avec les sources indiquées plus bas. ${STRESS_WARNING}`}
          csv={{
            headers: ["Territoire", ...Object.values(stress.channels).map((c) => c.label)],
            rows: territories.map((t) => [t.name, ...Object.keys(stress.channels).map((k) => stress.exposure[t.name]?.[k] ?? null)]),
          }}
        >
          <ExposureMatrix stress={stress} territories={territories} focusId={focusId} onFocus={(id) => select({ territory: id }, "consequences")} />
        </ChartFrame>
      </section>

      {/* E. Carte */}
      <section className="flex flex-col gap-4">
        <SectionTitle id="carte-risques" title="Carte des risques" lead="La carte de la région, colorée selon la couche choisie : perte ou gain dans un scénario, résilience, exposition à un canal ou Pulse Score." />
        <TerritoryExplorer
          anchorId="carte-risques-explorer"
          geo={geo.data}
          rows={rows}
          ranking={rankingQuery.data?.items ?? []}
          focus={rows.find((r) => r.territory.territory_id === territoryId) ?? null}
          selectedId={focusId}
          visibleIds={null}
          onFocus={(id) => select({ territory: id })}
          onOpen={(id) => navigate(sheetHref(id))}
          attribution={geo.data?.source?.attribution ? `Limites : ${geo.data.source.attribution}${geo.data.source.licence ? `, licence ${geo.data.source.licence}` : ""}. ${STRESS_WARNING}` : STRESS_WARNING}
          layer={map.layer}
          layerControls={map.controls}
        />
      </section>

      {/* F. Résilience */}
      <section className="flex flex-col gap-4">
        <SectionTitle
          id="resilience"
          title="Résilience territoriale"
          lead="La résilience est relative au panel des 8 territoires : 100 = plus petite perte moyenne dans les scénarios de crise, 0 = plus grande. Ce n'est pas une probabilité de résister à un choc."
        />
        <div className="grid items-start gap-5 xl:grid-cols-2">
          <ChartFrame title="Classement de résilience" subtitle="Calculé par le module d'analyse sur les 6 scénarios de crise (le scénario favorable n'y entre pas)." footnote={STRESS_WARNING}>
            <ResilienceBars entries={ranking} focusId={focusId} onFocus={(id) => select({ territory: id })} />
          </ChartFrame>
          <ChartFrame
            title="Pulse Score × résilience : les quatre profils"
            subtitle="Pointillés : médianes du panel, seuils utilisés par le moteur pour attribuer les profils."
            footnote="Profils et résilience du module d'analyse ; Pulse Score actuel."
          >
            <ProfileQuadrant
              points={ranking.flatMap((r) => {
                const pulse = pulseById.get(r.id);
                return typeof pulse === "number" ? [{ id: r.id, name: r.name, pulse, resilience: r.resilience, profile: r.profile }] : [];
              })}
              focusId={focusId}
              onFocus={(id) => select({ territory: id })}
            />
          </ChartFrame>
        </div>
      </section>

      {/* G. Canaux */}
      <section className="flex flex-col gap-4">
        <SectionTitle id="canaux" title="Canaux de transmission et calibration" lead="Par où chaque choc passe, ce qui est mesuré, ce qui est un proxy et ce qui reste une hypothèse d'analyste." />
        <StressWarning />
        <ChannelPanel stress={stress} indicators={indicators} />
        <Panel title="Méthode et limites connues">
          <div className="flex flex-col gap-2 text-small text-ink">
            <p>{stress.method}</p>
            {inert.length > 0 && (
              <p className="text-ink-2">
                Avec les données actuelles, seuls{" "}
                {shockedIndicators(stress)
                  .affected.map((k) => indicators?.find((i) => i.key === k)?.label ?? k)
                  .join(" et ")}{" "}
                transmettent les chocs. Les indicateurs suivants sont prévus par les élasticités mais absents des données, donc sans effet :{" "}
                {inert.map((k) => indicators?.find((i) => i.key === k)?.label ?? k).join(", ")}.
              </p>
            )}
            <p className="text-ink-2">
              Les scores étant bornés entre 0 et 100, un indicateur déjà au plancher ne peut plus baisser : la perte d'un territoire déjà fragile peut être sous-estimée.
            </p>
          </div>
        </Panel>
      </section>
    </div>
  );
}

export function CrashTestPage() {
  useDocumentTitle("Crash Test géopolitique");
  const summary = useApiQuery(endpoints.analyticsSummary());
  const { rows } = usePanel();
  const stress = summary.data?.stress_test ?? null;

  return (
    <>
      <PageHeader
        title="Crash Test géopolitique"
        lead="Que deviendrait l'économie de chaque territoire si l'Europe ralentissait, si la frontière de Bab Sebta fermait ou si les transferts des MRE chutaient ? Scénarios, conséquences, vulnérabilités et canaux, tels que calculés par le module d'analyse."
        context={[
          { label: "Période", value: summary.data?.meta.period ?? "—" },
          { label: "Analyses du", value: formatDate(summary.data?.meta.analytics.generated_at) ?? "—" },
        ]}
      />
      {summary.status === "loading" || rows.status === "loading" || rows.status === "idle" ? (
        <LoadingState shape="tiles" />
      ) : summary.status === "error" ? (
        <EmptyState title="Résultats du crash-test indisponibles" message="L'API n'a pas pu fournir la synthèse du module d'analyse. Réessayez plus tard." />
      ) : !stress || !summary.data ? (
        <EmptyState title="Aucun crash-test dans les résultats" message="Le module d'analyse n'a pas fourni de bloc stress_test pour cette période : aucun scénario n'est affiché, aucun n'est inventé." />
      ) : (
        <CrashTestContent stress={stress} summary={summary.data} rows={rows.data ?? []} />
      )}
    </>
  );
}
