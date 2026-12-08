import { describe, expect, it } from "vitest";

import type { StressTest } from "../types/contracts";
import {
  calibrationKind,
  channelCounts,
  consequence,
  maxAbsDelta,
  mostAffected,
  resilienceRanking,
  scenarioViews,
  shockedIndicators,
  signedPercent,
  signedPoints,
  vulnerabilityExtremes,
} from "./stress";

/** Bloc stress_test réduit, au format du moteur, construit pour le test (pas une donnée affichée). */
const row = (id: string, name: string, before: number, after: number, rb: number, ra: number, changes: Record<string, number> = {}, main: string | null = "border") => ({
  territory_id: id,
  territory_name: name,
  tpi_before: before,
  tpi_after: after,
  delta: Math.round((after - before) * 100) / 100,
  main_channel: main,
  indicator_changes: changes,
  exposure_known: true,
  rank_before: rb,
  rank_after: ra,
});

const stress: StressTest = {
  method: "m",
  headline: "B est le plus exposé",
  measured_finding: null,
  channels: {
    border: { label: "Économie frontalière", detail: "d", calibrate_with: "c" },
    eu_demand: { label: "Demande européenne", detail: "d", calibrate_with: "c" },
  },
  calibration: {
    border: { status: "hypothèse", source: null, note: "n" },
    eu_demand: { status: "mesuré (proxy)", source: "HCP-CEE-2024", note: "n" },
  },
  exposure: { Alpha: { border: 0, eu_demand: 0.5 }, Beta: { border: 1, eu_demand: 0.1 } },
  elasticities: { border: { unemployment_rate: -0.5, job_offers: 0.5 }, eu_demand: { establishment_count: 0.15 } },
  scenarios: {
    closure: {
      label: "Fermeture",
      story: "s",
      positive: false,
      shocks: { border: -1 },
      territories: [row("A", "Alpha", 60, 60, 1, 1, {}, null), row("B", "Beta", 50, 25, 2, 2, { unemployment_rate: 50, establishment_count: -30 })],
    },
    boom: {
      label: "Essor",
      story: "s",
      positive: true,
      shocks: { eu_demand: 0.2 },
      territories: [row("A", "Alpha", 60, 64, 1, 1, { establishment_count: 1.5 }, "eu_demand"), row("B", "Beta", 50, 51, 2, 2, { establishment_count: 0.3 }, "eu_demand")],
    },
  },
  territories: {
    A: { territory_name: "Alpha", mean_loss: 0, worst_scenario: "closure", worst_scenario_label: "Fermeture", worst_loss: 0, main_exposure: "eu_demand", main_exposure_label: "Demande européenne", losses: { closure: 0 }, resilience: 100, profile: "Fort et résilient" },
    B: { territory_name: "Beta", mean_loss: -25, worst_scenario: "closure", worst_scenario_label: "Fermeture", worst_loss: -25, main_exposure: "border", main_exposure_label: "Économie frontalière", losses: { closure: -25 }, resilience: 0, profile: "Double vulnérabilité" },
  },
};

describe("calibration des canaux", () => {
  it("reads the engine status without guessing", () => {
    expect(calibrationKind({ status: "mesuré (proxy)", source: "X", note: "" })).toBe("proxy");
    expect(calibrationKind({ status: "mesuré", source: "X", note: "" })).toBe("measured");
    expect(calibrationKind({ status: "hypothèse", source: null, note: "" })).toBe("hypothesis");
    expect(calibrationKind(undefined)).toBe("unknown");
    expect(channelCounts(stress)).toEqual({ measured: 0, proxy: 1, hypothesis: 1, unknown: 0, total: 2 });
  });
});

describe("scénarios", () => {
  it("keeps the favourable scenario as gains, sorted best first", () => {
    const [closure, boom] = scenarioViews(stress);
    expect(closure?.positive).toBe(false);
    expect(closure?.rows.map((r) => r.territory_id)).toEqual(["B", "A"]);
    expect(boom?.positive).toBe(true);
    expect(boom?.rows.map((r) => r.territory_id)).toEqual(["A", "B"]);
    expect(boom?.min).toBe(1);
    expect(boom?.max).toBe(4);
    expect(boom?.shocks).toEqual([{ channel: "eu_demand", label: "Demande européenne", shock: 0.2, kind: "proxy" }]);
  });

  it("lists the most affected territories, excluding zero variations", () => {
    const [closure, boom] = scenarioViews(stress);
    expect(mostAffected(closure!).map((r) => r.territory_id)).toEqual(["B"]);
    expect(mostAffected(boom!).map((r) => r.territory_id)).toEqual(["A", "B"]);
    expect(maxAbsDelta(stress)).toBe(25);
  });
});

describe("résilience", () => {
  it("ranks by the engine's resilience and finds both extremes", () => {
    expect(resilienceRanking(stress).map((r) => r.id)).toEqual(["A", "B"]);
    expect(vulnerabilityExtremes(stress)).toMatchObject({ mostVulnerable: { id: "B" }, mostResilient: { id: "A" } });
  });
});

describe("conséquences détaillées", () => {
  it("explains a loss with the engine's own channel, exposure and indicator changes", () => {
    const c = consequence(stress, "closure", "B");
    expect(c?.main).toMatchObject({ channel: "border", shock: -1, exposure: 1, kind: "hypothesis" });
    expect(c?.indicators).toEqual([
      { key: "unemployment_rate", change: 50 },
      { key: "establishment_count", change: -30 },
    ]);
    expect(c?.row.tpi_after).toBe(25);
    expect(c?.noEffect).toBeNull();
  });

  it("says why a variation is zero instead of hiding it", () => {
    expect(consequence(stress, "closure", "A")?.noEffect).toBe("zero-exposure");
    expect(consequence(stress, "absent", "A")).toBeNull();
  });

  it("separates indicators actually shocked from those absent from the data", () => {
    expect(shockedIndicators(stress)).toEqual({
      affected: ["establishment_count", "unemployment_rate"],
      planned: ["establishment_count", "job_offers", "unemployment_rate"],
      inert: ["job_offers"],
    });
  });

  it("formats signed values the French way", () => {
    expect(signedPercent(-0.25)).toBe("−25 %");
    expect(signedPercent(0.2)).toBe("+20 %");
    expect(signedPercent(41.6, true)).toBe("+41,6 %");
    expect(signedPoints(-22.95)).toBe("−22,95 pts");
    expect(signedPoints(0)).toBe("0 pts");
  });
});
