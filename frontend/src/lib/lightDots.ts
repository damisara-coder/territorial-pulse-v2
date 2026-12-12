/**
 * Carte de densité de points pour la luminosité nocturne (dot density map).
 *
 * Chaque province reçoit un nombre de points proportionnel à sa radiance moyenne × sa surface :
 * la densité visuelle des points (points par km²) suit donc la radiance mesurée, qui est elle-même
 * une moyenne par pixel. Les points sont placés AU HASARD dans la province (tirage déterministe,
 * graine dérivée de l'identifiant) : leur position ne représente pas l'emplacement réel des
 * lumières, que l'API ne fournit pas (seule la moyenne provinciale est servie). La légende le dit.
 */

import { geoArea, geoBounds, geoContains } from "d3-geo";
import type { Feature, MultiPolygon, Polygon } from "geojson";

export interface LightDot {
  territoryId: string;
  lon: number;
  lat: number;
  /** Facteur de taille 0,6–1,6, tiré au hasard, pour un rendu moins mécanique. */
  size: number;
  /** Tirage uniforme 0–1, pour varier l'intensité. */
  u: number;
}

type TerritoryFeature = Feature<Polygon | MultiPolygon, { territory_id: string }>;

/** Générateur pseudo-aléatoire déterministe (mulberry32). */
export function seededRandom(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hash(text: string): number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return h >>> 0;
}

/**
 * Nombre de points par territoire : `budget` points répartis au prorata de radiance × surface.
 * Un territoire sans valeur (null) ou à radiance nulle n'a aucun point ; jamais de minimum
 * artificiel, pour ne pas allumer une province qui ne l'est pas.
 */
export function dotCounts(
  features: readonly TerritoryFeature[],
  valueOf: (territoryId: string) => number | null,
  budget: number,
): Map<string, number> {
  const weights = features.map((f) => {
    const v = valueOf(f.properties.territory_id);
    return { id: f.properties.territory_id, w: v !== null && v > 0 ? v * geoArea(f) : 0 };
  });
  const total = weights.reduce((sum, x) => sum + x.w, 0);
  const counts = new Map<string, number>();
  for (const { id, w } of weights) counts.set(id, total > 0 ? Math.round((budget * w) / total) : 0);
  return counts;
}

/** Points lumineux de tous les territoires, positions tirées dans la géométrie réelle. */
export function lightDots(features: readonly TerritoryFeature[], valueOf: (territoryId: string) => number | null, budget = 2600): LightDot[] {
  const counts = dotCounts(features, valueOf, budget);
  const dots: LightDot[] = [];
  for (const feature of features) {
    const id = feature.properties.territory_id;
    const n = counts.get(id) ?? 0;
    if (n === 0) continue;
    const random = seededRandom(hash(id));
    const [[lon0, lat0], [lon1, lat1]] = geoBounds(feature);
    let placed = 0;
    for (let attempt = 0; placed < n && attempt < n * 80; attempt++) {
      const lon = lon0 + random() * (lon1 - lon0);
      const lat = lat0 + random() * (lat1 - lat0);
      if (!geoContains(feature, [lon, lat])) continue;
      dots.push({ territoryId: id, lon, lat, size: 0.6 + random(), u: random() });
      placed++;
    }
  }
  return dots;
}
