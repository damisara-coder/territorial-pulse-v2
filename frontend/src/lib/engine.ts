/**
 * Lecture typée des résultats du moteur d'analyse (Personne 2) transmis par l'API.
 *
 * Les champs propres au moteur (exposition aux chocs, priorité d'investissement, levier…)
 * arrivent comme champs supplémentaires de `analytics` : ces fonctions les lisent sans
 * jamais les recalculer ni les compléter. Une valeur absente reste null.
 */

import { getIndicator, getScoreDimension } from "./indicatorCatalog";
import type { AnalyticsResult, DashboardResponse, StressTest } from "../types/contracts";

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);
const num = (value: unknown): number | null => (typeof value === "number" && Number.isFinite(value) ? value : null);
const str = (value: unknown): string | null => (typeof value === "string" && value.length > 0 ? value : null);

// ---------------------------------------------------------------- champs du moteur par territoire

export interface Exposure {
  /** Perte de Pulse Score par scénario (points, négatif = perte). */
  losses: Record<string, number>;
  resilience: number | null;
  profile: string | null;
  meanLoss: number | null;
  worstLabel: string | null;
  worstLoss: number | null;
  mainExposureLabel: string | null;
}

export function readExposure(analytics: AnalyticsResult | null | undefined): Exposure | null {
  const raw = analytics?.["geopolitical_exposure"];
  if (!isRecord(raw) || !isRecord(raw.losses)) return null;
  const losses: Record<string, number> = {};
  for (const [key, value] of Object.entries(raw.losses)) {
    const loss = num(value);
    if (loss !== null) losses[key] = loss;
  }
  return {
    losses,
    resilience: num(raw.resilience),
    profile: str(raw.profile),
    meanLoss: num(raw.mean_loss),
    worstLabel: str(raw.worst_scenario_label),
    worstLoss: num(raw.worst_loss),
    mainExposureLabel: str(raw.main_exposure_label),
  };
}

export interface InvestmentPriority {
  priorityIndex: number | null;
  priorityRank: number | null;
  quadrant: string | null;
  need: number | null;
}

export function readInvestment(analytics: AnalyticsResult | null | undefined): InvestmentPriority | null {
  const raw = analytics?.["investment_priority"];
  if (!isRecord(raw)) return null;
  return {
    priorityIndex: num(raw.priority_index),
    priorityRank: num(raw.priority_rank),
    quadrant: str(raw.quadrant),
    need: num(raw.need),
  };
}

/** Message du moteur sur l'effort nécessaire pour gagner 5 points de Pulse Score. */
export function readLever(analytics: AnalyticsResult | null | undefined): { reachable: boolean | null; message: string } | null {
  const raw = analytics?.["lever_to_gain_5pts"];
  if (!isRecord(raw)) return null;
  const message = str(raw.message);
  return message ? { reachable: typeof raw.reachable === "boolean" ? raw.reachable : null, message } : null;
}

export function readTypologyExplanation(analytics: AnalyticsResult | null | undefined): string | null {
  return str(analytics?.["typology_explanation"]);
}

export function readGapToRegionalMean(analytics: AnalyticsResult | null | undefined): number | null {
  return num(analytics?.["gap_to_regional_mean"]);
}

// ---------------------------------------------------------------- profils (typologie du moteur)

export interface ProfileGroup {
  name: string;
  territoryIds: string[];
}

/** Profils présents dans le panel, du plus grand au plus petit. Un profil d'un seul territoire = profil unique. */
export function profileGroups(rows: DashboardResponse[]): ProfileGroup[] {
  const groups = new Map<string, string[]>();
  for (const row of rows) {
    const name = row.analytics?.typology;
    if (!name) continue;
    groups.set(name, [...(groups.get(name) ?? []), row.territory.territory_id]);
  }
  return [...groups.entries()]
    .map(([name, territoryIds]) => ({ name, territoryIds }))
    .sort((a, b) => b.territoryIds.length - a.territoryIds.length || a.name.localeCompare(b.name));
}

export function filterByProfile(rows: DashboardResponse[], profile: string | null): DashboardResponse[] {
  return profile ? rows.filter((row) => row.analytics?.typology === profile) : rows;
}

// ---------------------------------------------------------------- variables comparables (nuage de points)

export interface PanelVariable {
  key: string;
  label: string;
  /** Unité affichée sur l'axe. */
  unit: string;
  origin: "Données (Personne 1)" | "Moteur d'analyse (Personne 2)";
  read: (row: DashboardResponse) => number | null;
  fractionDigits: number;
}

const indicatorVariable = (key: string, unit: string, digits: number): PanelVariable => ({
  key,
  label: getIndicator(key).label,
  unit,
  origin: "Données (Personne 1)",
  read: (row) => num(row.indicators[key]),
  fractionDigits: digits,
});

const componentVariable = (key: string): PanelVariable => ({
  key: `score_${key}`,
  label: `Score ${getScoreDimension(key).label.toLowerCase()}`,
  unit: "sur 100",
  origin: "Moteur d'analyse (Personne 2)",
  read: (row) => num(row.analytics?.scores[key]),
  fractionDigits: 1,
});

export const PANEL_VARIABLES: readonly PanelVariable[] = [
  { key: "pulse_score", label: "Pulse Score", unit: "sur 100", origin: "Moteur d'analyse (Personne 2)", read: (r) => num(r.analytics?.pulse_score), fractionDigits: 1 },
  componentVariable("employment"),
  componentVariable("business"),
  componentVariable("tourism"),
  componentVariable("night_lights"),
  componentVariable("web"),
  indicatorVariable("unemployment_rate", "%", 1),
  indicatorVariable("establishment_count", "établissements", 0),
  indicatorVariable("population", "habitants", 0),
  indicatorVariable("tourism_activity", "nuitées", 0),
  indicatorVariable("night_lights", "nW·cm⁻²·sr⁻¹", 2),
  {
    key: "resilience",
    label: "Résilience aux chocs (relative au panel)",
    unit: "sur 100",
    origin: "Moteur d'analyse (Personne 2)",
    read: (r) => readExposure(r.analytics)?.resilience ?? null,
    fractionDigits: 1,
  },
  {
    key: "mean_loss",
    label: "Perte moyenne au crash-test",
    unit: "points de Pulse Score",
    origin: "Moteur d'analyse (Personne 2)",
    read: (r) => readExposure(r.analytics)?.meanLoss ?? null,
    fractionDigits: 1,
  },
  {
    key: "priority_index",
    label: "Indice de priorité d'investissement",
    unit: "indice",
    origin: "Moteur d'analyse (Personne 2)",
    read: (r) => readInvestment(r.analytics)?.priorityIndex ?? null,
    fractionDigits: 1,
  },
  {
    key: "gap_to_regional_mean",
    label: "Écart au Pulse Score régional",
    unit: "points",
    origin: "Moteur d'analyse (Personne 2)",
    read: (r) => readGapToRegionalMean(r.analytics),
    fractionDigits: 1,
  },
];

export function getVariable(key: string): PanelVariable | undefined {
  return PANEL_VARIABLES.find((variable) => variable.key === key);
}

/** Nombre de territoires pour lesquels la variable est mesurée. */
export function variableCoverage(variable: PanelVariable, rows: DashboardResponse[]): number {
  return rows.filter((row) => variable.read(row) !== null).length;
}

/** Une variable n'est proposée sur un axe que si au moins la moitié du panel est mesurée. */
export function isVariableUsable(variable: PanelVariable, rows: DashboardResponse[]): boolean {
  return rows.length > 0 && variableCoverage(variable, rows) * 2 >= rows.length;
}

// ---------------------------------------------------------------- matrices (heatmap)

export interface MatrixColumn {
  key: string;
  label: string;
  /** Précision affichée en en-tête (poids, statut mesuré / hypothèse). */
  note: string | null;
}

export interface Matrix {
  columns: MatrixColumn[];
  /** Colonnes connues du moteur mais sans aucune valeur pour ce panel (retirées, signalées en note). */
  excluded?: string[];
  rows: Array<{ territoryId: string; territoryName: string; values: Array<number | null> }>;
}

/** Territoires × composantes du Pulse Score (scores 0–100 du moteur). */
export function componentMatrix(rows: DashboardResponse[], weights: Record<string, number> | null | undefined): Matrix {
  const keys = weights
    ? Object.keys(weights).sort((a, b) => (weights[b] ?? 0) - (weights[a] ?? 0))
    : [...new Set(rows.flatMap((row) => Object.keys(row.analytics?.scores ?? {})))];
  return {
    columns: keys.map((key) => ({
      key,
      label: getScoreDimension(key).label,
      note: weights?.[key] !== undefined ? `poids ${Math.round((weights[key] ?? 0) * 100)} %` : null,
    })),
    rows: rows.map((row) => ({
      territoryId: row.territory.territory_id,
      territoryName: row.territory.territory_name,
      values: keys.map((key) => num(row.analytics?.scores[key])),
    })),
  };
}

/** Territoires × scénarios du crash-test (pertes de Pulse Score, en points). */
export function exposureMatrix(rows: DashboardResponse[], stress: StressTest | null | undefined): Matrix {
  const present = new Set(rows.flatMap((row) => Object.keys(readExposure(row.analytics)?.losses ?? {})));
  const all = stress ? Object.keys(stress.scenarios) : [...present];
  const keys = all.filter((key) => present.has(key));
  const label = (key: string) => stress?.scenarios[key]?.label ?? key;
  return {
    columns: keys.map((key) => ({ key, label: label(key), note: null })),
    excluded: all.filter((key) => !present.has(key)).map(label),
    rows: rows.map((row) => {
      const losses = readExposure(row.analytics)?.losses ?? {};
      return {
        territoryId: row.territory.territory_id,
        territoryName: row.territory.territory_name,
        values: keys.map((key) => losses[key] ?? null),
      };
    }),
  };
}

/** Part des canaux du crash-test dont l'exposition est une hypothèse d'analyste (et non une mesure). */
export function hypothesisShare(stress: StressTest | null | undefined): { hypotheses: number; total: number } | null {
  if (!stress) return null;
  const statuses = Object.values(stress.calibration ?? {});
  return { hypotheses: statuses.filter((c) => c.status.startsWith("hypoth")).length, total: statuses.length };
}
