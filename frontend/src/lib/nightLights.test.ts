import { describe, expect, it } from "vitest";

import type { DashboardResponse } from "../types/contracts";
import { nightLightsSummary } from "./nightLights";

/** Lignes réduites au format de l'API (valeurs de test, pas des données affichées). */
const row = (id: string, value: number | null, pulse: number | null = null, position: number | null = null) =>
  ({
    territory: { territory_id: id, territory_name: id },
    indicators: { night_lights: value, population: 1000 },
    sources: { night_lights: value === null ? null : "VIIRS-TEST" },
    indicator_years: value === null ? {} : { night_lights: 2023 },
    analytics: pulse === null ? null : { pulse_score: pulse },
    rank: position === null ? null : { position, total: 3 },
  }) as unknown as DashboardResponse;

describe("synthèse de la luminosité nocturne", () => {
  it("sorts by radiance, ranks the measured territories and keeps the engine ranks as given", () => {
    const s = nightLightsSummary([row("B", 0.5, 40, 3), row("A", 10, 60, 1), row("C", 2, 50, 2)]);
    expect(s.entries.map((e) => e.territoryId)).toEqual(["A", "C", "B"]);
    expect(s.entries.map((e) => e.lightRank)).toEqual([1, 2, 3]);
    expect(s.entries[2]?.pulseRank).toBe(3);
    expect(s.brightest?.territoryId).toBe("A");
    expect(s.dimmest?.territoryId).toBe("B");
    expect(s.ratio).toBe(20);
    expect(s.years).toEqual([2023]);
    expect(s.sources).toEqual(["VIIRS-TEST"]);
    expect(s.measured).toBe(3);
  });

  it("puts unmeasured territories last, without a rank, never as zero", () => {
    const s = nightLightsSummary([row("Z", null), row("A", 3), row("B", 1)]);
    expect(s.entries.map((e) => e.territoryId)).toEqual(["A", "B", "Z"]);
    const z = s.entries[2]!;
    expect(z.value).toBeNull();
    expect(z.lightRank).toBeNull();
    expect(z.source).toBeNull();
    expect(s.measured).toBe(2);
    expect(s.total).toBe(3);
  });

  it("gives no ratio with fewer than two values", () => {
    expect(nightLightsSummary([row("A", 3), row("B", null)]).ratio).toBeNull();
    expect(nightLightsSummary([]).brightest).toBeNull();
  });
});
