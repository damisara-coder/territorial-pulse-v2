/**
 * Couches de la carte territoriale : ce qui colore chaque territoire.
 *
 * Pulse Score (défaut), résilience, perte dans un scénario de crise, gain dans un scénario
 * favorable, exposition à un canal. Toutes les valeurs viennent du moteur (via l'API) ; une
 * valeur absente reste absente (hachures « non mesuré »), une variation nulle est neutre.
 */

import { rampColor, stepBounds, stepOf, type Ramp } from "./colors";
import { formatNumber } from "./format";
import { CALIBRATION_LABELS, calibrationKind, exposureOf, signedPoints } from "./stress";
import type { DashboardResponse, StressTest } from "../types/contracts";

export type LayerKind = "pulse" | "resilience" | "loss" | "gain" | "exposure";

export interface MapLayer {
  id: string;
  kind: LayerKind;
  /** Titre de la carte et de la légende. */
  title: string;
  /** Libellé de la valeur dans l'infobulle. */
  valueLabel: string;
  ramp: Ramp;
  domain: [number, number];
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

export function layerColor(layer: MapLayer, value: number | null): string {
  if (value === null) return "url(#map-missing)";
  if (layer.zeroNeutral && value === 0) return "var(--color-surface-3)";
  return rampColor(layer.ramp, stepOf(value, layer.domain));
}

/** Classe de légende d'une valeur : null = absente, "zero" = variation nulle, sinon 0–4. */
export function layerStep(layer: MapLayer, value: number | null): number | "zero" | null {
  if (value === null) return null;
  if (layer.zeroNeutral && value === 0) return "zero";
  return stepOf(value, layer.domain);
}

export function legendBounds(layer: MapLayer, step: number): [number, number] {
  return stepBounds(step, layer.domain);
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
