/**
 * Lecture du crash-test géopolitique du moteur (stress_test, Personne 2).
 *
 * Rien n'est recalculé : scores avant / après, variations, rangs, canal principal, effets sur
 * les indicateurs, résilience et profils viennent tels quels du moteur. Ce module trie, filtre
 * et met en forme. Le scénario favorable (positive: true) est traité comme un gain, jamais comme
 * une perte ; une variation de 0 est un résultat calculé (aucun choc ressenti), pas une absence.
 */

import type { StressCalibration, StressScenarioRow, StressTest } from "../types/contracts";

// ---------------------------------------------------------------- calibration des canaux

export type CalibrationKind = "measured" | "proxy" | "hypothesis" | "unknown";

export const CALIBRATION_LABELS: Record<CalibrationKind, string> = {
  measured: "Mesuré",
  proxy: "Proxy mesuré",
  hypothesis: "Hypothèse d'analyste",
  unknown: "Statut non déclaré",
};

/** Statut déclaré par le moteur : « mesuré », « mesuré (proxy) », « hypothèse ». */
export function calibrationKind(calibration: StressCalibration | null | undefined): CalibrationKind {
  const status = (calibration?.status ?? "").toLowerCase();
  if (status.includes("proxy")) return "proxy";
  if (status.startsWith("mesur")) return "measured";
  if (status.startsWith("hypoth")) return "hypothesis";
  return "unknown";
}

export function channelCounts(stress: StressTest): Record<CalibrationKind, number> & { total: number } {
  const counts = { measured: 0, proxy: 0, hypothesis: 0, unknown: 0, total: 0 };
  for (const key of Object.keys(stress.channels)) {
    counts[calibrationKind(stress.calibration[key])] += 1;
    counts.total += 1;
  }
  return counts;
}

// ---------------------------------------------------------------- scénarios

export interface ShockView {
  channel: string;
  label: string;
  /** Choc relatif (ex. -0.25). */
  shock: number;
  kind: CalibrationKind;
}

export interface ScenarioView {
  key: string;
  label: string;
  story: string;
  positive: boolean;
  shocks: ShockView[];
  /** Territoires du plus touché au moins touché (pertes) ou du plus gros gain au plus petit. */
  rows: StressScenarioRow[];
  /** Variations extrêmes du scénario (points). */
  min: number;
  max: number;
  /** Nombre de territoires dont le rang change. */
  rankChanges: number;
}

export function scenarioViews(stress: StressTest): ScenarioView[] {
  return Object.entries(stress.scenarios).map(([key, scenario]) => {
    const rows = [...(scenario.territories ?? [])].sort((a, b) => (scenario.positive ? b.delta - a.delta : a.delta - b.delta));
    const deltas = rows.map((r) => r.delta);
    return {
      key,
      label: scenario.label,
      story: scenario.story,
      positive: scenario.positive === true,
      shocks: Object.entries(scenario.shocks).map(([channel, shock]) => ({
        channel,
        label: stress.channels[channel]?.label ?? channel,
        shock,
        kind: calibrationKind(stress.calibration[channel]),
      })),
      rows,
      min: deltas.length ? Math.min(...deltas) : 0,
      max: deltas.length ? Math.max(...deltas) : 0,
      rankChanges: rows.filter((r) => r.rank_before !== r.rank_after).length,
    };
  });
}

/** Les n territoires les plus touchés (pertes) ou les plus avantagés (gains) ; les variations nulles sont exclues. */
export function mostAffected(view: ScenarioView, n = 3): StressScenarioRow[] {
  return view.rows.filter((r) => (view.positive ? r.delta > 0 : r.delta < 0)).slice(0, n);
}

/** Plus grande variation absolue, tous scénarios confondus : borne commune des couleurs. */
export function maxAbsDelta(stress: StressTest): number {
  let max = 0;
  for (const scenario of Object.values(stress.scenarios)) {
    for (const row of scenario.territories ?? []) max = Math.max(max, Math.abs(row.delta));
  }
  return max;
}

export function scenarioRow(stress: StressTest, scenarioKey: string, territoryId: string): StressScenarioRow | null {
  return stress.scenarios[scenarioKey]?.territories?.find((r) => r.territory_id === territoryId) ?? null;
}

// ---------------------------------------------------------------- résilience

export interface ResilienceEntry {
  id: string;
  name: string;
  resilience: number;
  profile: string;
  meanLoss: number;
  worstLabel: string;
  worstLoss: number;
}

/** Classement par résilience décroissante (synthèse du moteur sur les scénarios défavorables). */
export function resilienceRanking(stress: StressTest): ResilienceEntry[] {
  return Object.entries(stress.territories)
    .map(([id, t]) => ({
      id,
      name: t.territory_name,
      resilience: t.resilience,
      profile: t.profile,
      meanLoss: t.mean_loss,
      worstLabel: t.worst_scenario_label,
      worstLoss: t.worst_loss,
    }))
    .sort((a, b) => b.resilience - a.resilience || a.name.localeCompare(b.name, "fr"));
}

/** Plus vulnérable = plus forte perte moyenne (critère du `headline` du moteur) ; plus résilient = la plus faible. */
export function vulnerabilityExtremes(stress: StressTest): { mostVulnerable: ResilienceEntry; mostResilient: ResilienceEntry } | null {
  const ranking = resilienceRanking(stress);
  if (ranking.length === 0) return null;
  const byLoss = [...ranking].sort((a, b) => a.meanLoss - b.meanLoss);
  return { mostVulnerable: byLoss[0]!, mostResilient: byLoss[byLoss.length - 1]! };
}

// ---------------------------------------------------------------- exposition et indicateurs

/** Exposition d'un territoire aux 6 canaux (le moteur l'indexe par nom de territoire). */
export function exposureOf(stress: StressTest, territoryId: string): Record<string, number> | null {
  const name = stress.territories[territoryId]?.territory_name;
  return (name && stress.exposure[name]) || null;
}

/**
 * Indicateurs prévus par les élasticités et indicateurs réellement touchés par les chocs
 * (présents dans les données). Les autres n'ont aucun effet sur les résultats actuels.
 */
export function shockedIndicators(stress: StressTest): { affected: string[]; planned: string[]; inert: string[] } {
  const affected = new Set<string>();
  for (const scenario of Object.values(stress.scenarios)) {
    for (const row of scenario.territories ?? []) Object.keys(row.indicator_changes ?? {}).forEach((k) => affected.add(k));
  }
  const planned = new Set<string>();
  for (const map of Object.values(stress.elasticities ?? {})) Object.keys(map).forEach((k) => planned.add(k));
  return { affected: [...affected].sort(), planned: [...planned].sort(), inert: [...planned].filter((k) => !affected.has(k)).sort() };
}

// ---------------------------------------------------------------- conséquences détaillées

export interface ChannelImpact extends ShockView {
  /** Exposition du territoire au canal (0–1), null si non renseignée. */
  exposure: number | null;
}

export interface Consequence {
  territoryId: string;
  territoryName: string;
  scenario: ScenarioView;
  row: StressScenarioRow;
  /** Canal principal désigné par le moteur (main_channel), avec son choc et l'exposition. */
  main: ChannelImpact | null;
  /** Tous les canaux choqués par le scénario, exposition du territoire comprise. */
  channels: ChannelImpact[];
  /** Variations d'indicateurs (indicator_changes), de la plus forte à la plus faible en valeur absolue. */
  indicators: { key: string; change: number }[];
  rankShift: number;
  /** Pourquoi la variation est nulle, si elle l'est. */
  noEffect: "zero-exposure" | "no-indicator" | null;
}

export function consequence(stress: StressTest, scenarioKey: string, territoryId: string): Consequence | null {
  const view = scenarioViews(stress).find((v) => v.key === scenarioKey);
  const row = scenarioRow(stress, scenarioKey, territoryId);
  if (!view || !row) return null;
  const exposure = exposureOf(stress, territoryId);
  const channels: ChannelImpact[] = view.shocks.map((s) => ({ ...s, exposure: exposure?.[s.channel] ?? null }));
  const indicators = Object.entries(row.indicator_changes ?? {})
    .map(([key, change]) => ({ key, change }))
    .sort((a, b) => Math.abs(b.change) - Math.abs(a.change));
  const noEffect =
    row.delta !== 0 || indicators.length > 0 ? null : channels.every((c) => (c.exposure ?? 0) === 0) ? "zero-exposure" : "no-indicator";
  return {
    territoryId,
    territoryName: row.territory_name,
    scenario: view,
    row,
    main: channels.find((c) => c.channel === row.main_channel) ?? null,
    channels,
    indicators,
    rankShift: row.rank_before - row.rank_after,
    noEffect,
  };
}

/** Pourcentage signé à la française : -0.25 → « −25 % », 0.2 → « +20 % ». */
export function signedPercent(ratio: number, alreadyPercent = false): string {
  const value = alreadyPercent ? ratio : ratio * 100;
  const text = Math.abs(value).toLocaleString("fr-FR", { maximumFractionDigits: 1 });
  return `${value > 0 ? "+" : value < 0 ? "−" : ""}${text} %`;
}

/** Points signés : -22.95 → « −22,95 pts » (2 décimales au plus, comme le moteur). */
export function signedPoints(points: number): string {
  const text = Math.abs(points).toLocaleString("fr-FR", { maximumFractionDigits: 2 });
  return `${points > 0 ? "+" : points < 0 ? "−" : ""}${text} pts`;
}
