/**
 * Synthèse d'affichage de la luminosité nocturne (indicateur `night_lights` du jeu de données
 * de la Personne 1) : tri, extrêmes et rangs, sans aucune normalisation ni score.
 *
 * Seules opérations faites ici : trier les valeurs reçues et diviser la plus forte par la plus
 * faible pour dire « combien de fois plus lumineux ». Pas de moyenne régionale : la radiance
 * est une moyenne par pixel, et une moyenne de moyennes de provinces de tailles différentes
 * serait fausse sans le nombre de pixels, que l'API ne fournit pas.
 */

import type { DashboardResponse } from "../types/contracts";

export const NIGHT_LIGHTS_KEY = "night_lights";

export interface NightLightsEntry {
  territoryId: string;
  name: string;
  /** Radiance moyenne (nW·cm⁻²·sr⁻¹), null si non mesurée. */
  value: number | null;
  year: number | null;
  source: string | null;
  /** Rang de luminosité (1 = plus lumineux) parmi les territoires mesurés, null si non mesuré. */
  lightRank: number | null;
  /** Pulse Score et rang calculés par le module d'analyse (affichés tels quels). */
  pulseScore: number | null;
  pulseRank: number | null;
  population: number | null;
}

export interface NightLightsSummary {
  /** Territoires mesurés par radiance décroissante, puis les non mesurés (ordre alphabétique). */
  entries: NightLightsEntry[];
  measured: number;
  total: number;
  brightest: NightLightsEntry | null;
  dimmest: NightLightsEntry | null;
  /** Plus forte radiance / plus faible ; null si moins de 2 valeurs ou plus faible ≤ 0. */
  ratio: number | null;
  years: number[];
  sources: string[];
}

const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);

export function nightLightsSummary(rows: readonly DashboardResponse[]): NightLightsSummary {
  const base = rows.map((row) => {
    const value = num(row.indicators[NIGHT_LIGHTS_KEY]);
    return {
      territoryId: row.territory.territory_id,
      name: row.territory.territory_name,
      value,
      year: value === null ? null : num(row.indicator_years?.[NIGHT_LIGHTS_KEY]),
      source: value === null ? null : (row.sources[NIGHT_LIGHTS_KEY] ?? null),
      lightRank: null as number | null,
      pulseScore: num(row.analytics?.pulse_score),
      pulseRank: row.rank?.position ?? null,
      population: num(row.indicators.population),
    };
  });
  const measured = base.filter((e) => e.value !== null).sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
  measured.forEach((entry, index) => {
    entry.lightRank = index + 1;
  });
  const missing = base.filter((e) => e.value === null).sort((a, b) => a.name.localeCompare(b.name, "fr"));
  const brightest = measured[0] ?? null;
  const dimmest = measured[measured.length - 1] ?? null;
  const ratio =
    measured.length >= 2 && brightest?.value != null && dimmest?.value != null && dimmest.value > 0 ? brightest.value / dimmest.value : null;
  return {
    entries: [...measured, ...missing],
    measured: measured.length,
    total: rows.length,
    brightest,
    dimmest,
    ratio,
    years: [...new Set(measured.map((e) => e.year).filter((y): y is number => y !== null))].sort(),
    sources: [...new Set(measured.map((e) => e.source).filter((s): s is string => s !== null && s !== ""))],
  };
}

/**
 * Description documentée des sources de radiance connues (docs/data_sources.md de la Personne 1).
 * Une source absente de cette table est affichée avec son seul identifiant.
 */
export const NIGHT_LIGHTS_SOURCES: Record<string, { product: string; detail: string }> = {
  "VIIRS-GEE-V22": {
    product: "NOAA VIIRS Day/Night Band, composite annuel V2.2 (bande average_masked)",
    detail:
      "Moyenne des pixels d'environ 463 m de chaque province, calculée sur Google Earth Engine à partir des limites du pipeline de données.",
  },
};
