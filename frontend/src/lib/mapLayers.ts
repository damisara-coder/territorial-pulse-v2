/**
 * Couches de la carte territoriale : ce qui colore chaque territoire.
 *
 * Pulse Score (défaut), résilience, perte dans un scénario de crise, gain dans un scénario
 * favorable, exposition à un canal : valeurs du moteur (via l'API). Luminosité nocturne :
 * valeur brute du jeu de données de la Personne 1, affichée telle quelle. Une valeur absente
 * reste absente (hachures « non mesuré »), une variation nulle est neutre.
 */

import { logStepBounds, logStepOf, rampColor, stepBounds, stepOf, type Ramp } from "./colors";
import { formatNumber } from "./format";
import { getIndicator } from "./indicatorCatalog";
import { CALIBRATION_LABELS, calibrationKind, exposureOf, signedPoints } from "./stress";
import type { AnalyticsSummaryResponse, DashboardResponse, StressTest } from "../types/contracts";

export type LayerKind = "pulse" | "resilience" | "loss" | "gain" | "exposure" | "night_lights";

export interface MapLayer {
  id: string;
  kind: LayerKind;
  /** Titre de la carte et de la légende. */
  title: string;
  /** Libellé de la valeur dans l'infobulle. */
  valueLabel: string;
  ramp: Ramp;
  domain: [number, number];
  /** Classes linéaires (défaut) ou logarithmiques (grandeur positive très asymétrique). */
  scale?: "linear" | "log";
  /** Provenance affichée sous la carte (source et millésime), pour une valeur brute. */
  source?: string | null;
  /** 0 = aucune variation : case neutre, pas la première classe de couleur. */
  zeroNeutral: boolean;
  /** Valeurs d'hypothèse d'analyste : hachures sur la carte. */
  hatched: boolean;
  note: string | null;
  /** Intensité (≥ 0) servant à la couleur ; null = pas de valeur. */
  value: (territoryId: string) => number | null;
  /** Valeur affichée (étiquettes, infobulle). */
  text: (territoryId: string) => string | null;
  /** Bornes de légende. */
  format: (value: number) => string;
}

const one = (n: number) => formatNumber(n, 1) ?? "";

function classOf(layer: MapLayer, value: number): number {
  return layer.scale === "log" ? logStepOf(value, layer.domain) : stepOf(value, layer.domain);
}

export function layerColor(layer: MapLayer, value: number | null): string {
  if (value === null) return "url(#map-missing)";
  if (layer.zeroNeutral && value === 0) return "var(--color-surface-3)";
  return rampColor(layer.ramp, classOf(layer, value));
}

/** Classe de légende d'une valeur : null = absente, "zero" = variation nulle, sinon 0–4. */
export function layerStep(layer: MapLayer, value: number | null): number | "zero" | null {
  if (value === null) return null;
  if (layer.zeroNeutral && value === 0) return "zero";
  return classOf(layer, value);
}

export function legendBounds(layer: MapLayer, step: number): [number, number] {
  return layer.scale === "log" ? logStepBounds(step, layer.domain) : stepBounds(step, layer.domain);
}

export function pulseLayer(rows: readonly DashboardResponse[]): MapLayer {
  const byId = new Map(rows.map((r) => [r.territory.territory_id, r.analytics?.pulse_score ?? null]));
  return {
    id: "pulse",
    kind: "pulse",
    title: "Pulse Score par territoire",
    valueLabel: "Pulse Score",
    ramp: "seq",
    domain: [0, 100],
    zeroNeutral: false,
    hatched: false,
    note: null,
    value: (id) => byId.get(id) ?? null,
    text: (id) => {
      const v = byId.get(id);
      return v === null || v === undefined ? null : one(v);
    },
    format: (v) => formatNumber(v, 0) ?? "",
  };
}

export function resilienceLayer(stress: StressTest): MapLayer {
  return {
    id: "resilience",
    kind: "resilience",
    title: "Résilience aux chocs extérieurs (relative au panel)",
    valueLabel: "Résilience",
    ramp: "seq",
    domain: [0, 100],
    zeroNeutral: false,
    hatched: false,
    note: "100 = plus petite perte moyenne des 8 territoires, 0 = plus grande. Ce n'est pas une probabilité de résister à un choc.",
    value: (id) => stress.territories[id]?.resilience ?? null,
    text: (id) => {
      const v = stress.territories[id]?.resilience;
      return v === undefined ? null : `${one(v)} / 100`;
    },
    format: (v) => formatNumber(v, 0) ?? "",
  };
}

/** Perte (scénario de crise) ou gain (scénario favorable) dans un scénario donné. */
export function scenarioLayer(stress: StressTest, key: string): MapLayer | null {
  const scenario = stress.scenarios[key];
  if (!scenario) return null;
  const deltas = new Map(scenario.territories.map((r) => [r.territory_id, r.delta]));
  const positive = scenario.positive === true;
  const magnitude = (id: string) => {
    const d = deltas.get(id);
    if (d === undefined) return null;
    return positive ? Math.max(d, 0) : Math.max(-d, 0);
  };
  const max = Math.max(0, ...[...deltas.keys()].map((id) => magnitude(id) ?? 0));
  return {
    id: `${positive ? "gain" : "loss"}:${key}`,
    kind: positive ? "gain" : "loss",
    title: `${positive ? "Gain" : "Perte"} de Pulse Score : ${scenario.label}`,
    valueLabel: positive ? "Gain" : "Perte",
    ramp: positive ? "seq" : "loss",
    domain: [0, max || 1],
    zeroNeutral: true,
    hatched: false,
    note: positive ? "Scénario favorable : gains de points calculés par le moteur." : "Points perdus si le scénario se produisait (crash-test du moteur).",
    value: magnitude,
    text: (id) => {
      const d = deltas.get(id);
      return d === undefined ? null : signedPoints(d);
    },
    format: (v) => one(v),
  };
}

export function exposureLayer(stress: StressTest, channel: string): MapLayer | null {
  const info = stress.channels[channel];
  if (!info) return null;
  const kind = calibrationKind(stress.calibration[channel]);
  const value = (id: string) => {
    const v = exposureOf(stress, id)?.[channel];
    return v === undefined ? null : v;
  };
  return {
    id: `exposure:${channel}`,
    kind: "exposure",
    title: `Exposition au canal : ${info.label}`,
    valueLabel: "Exposition",
    ramp: "exp",
    domain: [0, 1],
    zeroNeutral: false,
    hatched: kind === "hypothesis",
    note: `${CALIBRATION_LABELS[kind]}${stress.calibration[channel]?.source ? ` (${stress.calibration[channel]?.source})` : ""}. ${info.detail}.`,
    value,
    text: (id) => {
      const v = value(id);
      return v === null ? null : `${formatNumber(v, 2)} sur 1`;
    },
    format: (v) => formatNumber(v, 1) ?? "",
  };
}

/** Radiance avec 2 décimales sous 1, 1 au-delà : 0,35 / 4,7 / 10,9. */
function radiance(value: number): string {
  return formatNumber(value, value < 1 ? 2 : 1) ?? "";
}

/**
 * Luminosité nocturne : radiance moyenne VIIRS par territoire, valeur brute du jeu de données
 * de la Personne 1 (indicateur `night_lights`). Aucun calcul : ni normalisation, ni score.
 * `inIndex` : true / false si le moteur d'analyse dit l'avoir intégrée ou non au Pulse Score,
 * null s'il ne le dit pas. Retourne null si aucun territoire n'a de valeur.
 */
export function nightLightsLayer(rows: readonly DashboardResponse[], inIndex: boolean | null): MapLayer | null {
  const key = "night_lights";
  const values = new Map<string, number>();
  for (const row of rows) {
    const v = row.indicators[key];
    if (typeof v === "number" && Number.isFinite(v)) values.set(row.territory.territory_id, v);
  }
  if (values.size === 0) return null;
  const all = [...values.values()];
  const min = Math.min(...all);
  const max = Math.max(...all);
  // Échelle log seulement si elle a un sens : valeurs > 0 et écart d'au moins un facteur 10.
  const log = min > 0 && max / min >= 10;
  const years = [...new Set(rows.filter((r) => values.has(r.territory.territory_id)).map((r) => r.indicator_years?.[key]).filter((y): y is number => typeof y === "number"))].sort();
  const sources = [...new Set(rows.filter((r) => values.has(r.territory.territory_id)).map((r) => r.sources[key]).filter((s): s is string => typeof s === "string" && s !== ""))];
  const definition = getIndicator(key);
  const yearText = years.length === 0 ? "" : years.length === 1 ? ` ${years[0]}` : ` ${years[0]}–${years[years.length - 1]}`;
  // Précautions du catalogue (signal indirect) résumées ; le texte complet est dans la fiche et la méthodologie.
  const notes = [
    "Signal satellite indirect, pas une mesure économique : une densité de lumière par pixel, pas un volume.",
    log ? "Classes en échelle logarithmique." : null,
    inIndex === false ? "Pas encore intégrée au Pulse Score par le module d'analyse." : null,
  ];
  return {
    id: "night_lights",
    kind: "night_lights",
    title: `Luminosité nocturne : radiance moyenne VIIRS${yearText}`,
    valueLabel: `Radiance (${definition.unit})`,
    ramp: "night",
    domain: [min, max],
    scale: log ? "log" : "linear",
    zeroNeutral: false,
    hatched: false,
    note: notes.filter((n): n is string => n !== null).join(" "),
    source: `Source : ${sources.length > 0 ? sources.join(", ") : "non déclarée"}${yearText ? `, année${yearText}` : ""}${values.size < rows.length ? ` (${values.size} territoires sur ${rows.length} renseignés)` : ""}.`,
    value: (id) => values.get(id) ?? null,
    text: (id) => {
      const v = values.get(id);
      return v === undefined ? null : radiance(v);
    },
    format: radiance,
  };
}

/**
 * Ce que dit le moteur d'analyse d'un indicateur : false s'il le déclare manquant ou écarté de
 * l'indice, true s'il figure dans sa méthode sans réserve, null si le moteur ne dit rien.
 */
export function indicatorInIndex(summary: AnalyticsSummaryResponse | null | undefined, key: string): boolean | null {
  const meta = summary?.engine_meta;
  if (!summary?.available || !meta) return null;
  if ((meta.missing_indicators ?? []).includes(key) || key in (meta.excluded_indicators ?? {})) return false;
  return (summary.methodology?.indicators ?? []).some((i) => i.key === key) ? true : null;
}
