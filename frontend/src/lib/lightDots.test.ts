import { geoArea, geoContains } from "d3-geo";
import type { Feature, Polygon } from "geojson";
import { describe, expect, it } from "vitest";

import { rewindGeometry } from "./geo";
import { dotCounts, lightDots, seededRandom } from "./lightDots";

/** Carré de côté `size` degrés, au format attendu par d3 (orientation corrigée comme sur la carte). */
const square = (id: string, lon: number, lat: number, size: number): Feature<Polygon, { territory_id: string }> => ({
  type: "Feature",
  properties: { territory_id: id },
  geometry: rewindGeometry({
    type: "Polygon",
    coordinates: [[[lon, lat], [lon + size, lat], [lon + size, lat + size], [lon, lat + size], [lon, lat]]],
  }),
});

const A = square("A", -6, 35, 0.2);
const B = square("B", -5, 35, 0.4); // quatre fois la surface de A

describe("carte de densité de points lumineux", () => {
  it("gives each territory dots in proportion to radiance × area, so dot density follows radiance", () => {
    const values: Record<string, number> = { A: 10, B: 2.5 };
    const counts = dotCounts([A, B], (id) => values[id] ?? null, 1000);
    // Même radiance × surface (10 × 1 = 2,5 × 4) : même nombre de points…
    expect(Math.abs((counts.get("A") ?? 0) - (counts.get("B") ?? 0)) <= 2).toBe(true);
    // … donc une densité 4 fois plus forte pour A, la plus lumineuse.
    const density = (id: string, f: typeof A) => (counts.get(id) ?? 0) / geoArea(f);
    expect(density("A", A) / density("B", B)).toBeCloseTo(4, 1);
  });

  it("never lights a territory without a measured radiance", () => {
    const counts = dotCounts([A, B], (id) => (id === "A" ? 3 : null), 500);
    expect(counts.get("B")).toBe(0);
    expect(counts.get("A")).toBe(500);
    expect(lightDots([A, B], (id) => (id === "A" ? 3 : null), 200).every((d) => d.territoryId === "A")).toBe(true);
  });

  it("places every dot inside its real geometry, deterministically", () => {
    const first = lightDots([A, B], () => 1, 300);
    const second = lightDots([A, B], () => 1, 300);
    expect(first).toEqual(second);
    expect(first.length).toBeGreaterThan(290);
    for (const dot of first) expect(geoContains(dot.territoryId === "A" ? A : B, [dot.lon, dot.lat])).toBe(true);
  });

  it("uses a stable pseudo-random sequence", () => {
    const r = seededRandom(42);
    const values = [r(), r(), r()];
    expect(values.every((v) => v >= 0 && v < 1)).toBe(true);
    expect(seededRandom(42)()).toBe(values[0]);
  });
});
