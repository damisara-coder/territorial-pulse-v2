import { describe, expect, it } from "vitest";

import type { DashboardResponse, StressTest } from "../types/contracts";
import type { AnalyticsSummaryResponse } from "../types/contracts";
import { exposureLayer, indicatorInIndex, layerColor, layerStep, legendBounds, nightLightsLayer, pulseLayer, resilienceLayer, scenarioLayer } from "./mapLayers";

/** Données réduites au format de l'API, construites pour le test (pas des données affichées). */
const row = (id: string, delta: number) => ({
  territory_id: id,
  territory_name: id,
  tpi_before: 50,
  tpi_after: 50 + delta,
  delta,
  main_channel: null,
  indicator_changes: {},
  exposure_known: true,
  rank_before: 1,
  rank_after: 1,
});
const stress = {
  method: "",
  headline: null,
  measured_finding: null,
  channels: { border: { label: "Frontière", detail: "Bab Sebta", calibrate_with: "" }, eu_demand: { label: "Demande UE", detail: "Export", calibrate_with: "" } },
  calibration: { border: { status: "hypothèse", source: null, note: "" }, eu_demand: { status: "mesuré (proxy)", source: "HCP-CEE-2024", note: "" } },
  exposure: { Alpha: { border: 1, eu_demand: 0 } },
  elasticities: {},
  scenarios: {
    closure: { label: "Fermeture", story: "", positive: false, shocks: { border: -1 }, territories: [row("A", -20), row("B", 0)] },
    boom: { label: "Essor", story: "", positive: true, shocks: { eu_demand: 0.2 }, territories: [row("A", 4), row("B", 2)] },
  },
  territories: {
    A: { territory_name: "Alpha", mean_loss: -20, worst_scenario: "closure", worst_scenario_label: "Fermeture", worst_loss: -20, main_exposure: "border", main_exposure_label: "Frontière", losses: {}, resilience: 0, profile: "Double vulnérabilité" },
  },
} as StressTest;

describe("couches de la carte", () => {
  it("keeps the Pulse Score layer as the default colouring", () => {
    const rows = [{ territory: { territory_id: "A" }, analytics: { pulse_score: 88.7 } }, { territory: { territory_id: "B" }, analytics: null }] as unknown as DashboardResponse[];
    const layer = pulseLayer(rows);
    expect(layer.value("A")).toBe(88.7);
    expect(layerColor(layer, layer.value("A"))).toBe("var(--color-seq-5)");
    expect(layer.value("B")).toBeNull();
    expect(layerColor(layer, layer.value("B"))).toBe("url(#map-missing)");
  });

  it("colours a crisis as losses and leaves a zero variation neutral", () => {
    const layer = scenarioLayer(stress, "closure")!;
    expect(layer.kind).toBe("loss");
    expect(layer.value("A")).toBe(20);
    expect(layer.text("A")).toBe("−20 pts");
    expect(layerColor(layer, layer.value("A"))).toBe("var(--color-loss-5)");
    expect(layerStep(layer, layer.value("B"))).toBe("zero");
    expect(layerColor(layer, layer.value("B"))).toBe("var(--color-surface-3)");
    expect(layer.value("Z")).toBeNull();
  });

  it("shows the favourable scenario as gains, never as losses", () => {
    const layer = scenarioLayer(stress, "boom")!;
    expect(layer.kind).toBe("gain");
    expect(layer.ramp).toBe("seq");
    expect(layer.text("A")).toBe("+4 pts");
    expect(layer.domain).toEqual([0, 4]);
  });

  it("hatches analyst hypotheses on the exposure layer, not measured proxies", () => {
    expect(exposureLayer(stress, "border")?.hatched).toBe(true);
    expect(exposureLayer(stress, "eu_demand")?.hatched).toBe(false);
    expect(exposureLayer(stress, "border")?.value("A")).toBe(1);
    expect(exposureLayer(stress, "eu_demand")?.value("A")).toBe(0);
    expect(resilienceLayer(stress).text("A")).toBe("0,0 / 100");
    expect(scenarioLayer(stress, "absent")).toBeNull();
  });
});

/** Lignes réduites au format de l'API (valeurs de test, pas des données affichées). */
const lightRow = (id: string, value: number | null, year: number | null = 2023) =>
  ({
    territory: { territory_id: id, territory_name: id },
    indicators: { night_lights: value },
    sources: { night_lights: value === null ? null : "VIIRS-TEST" },
    indicator_years: year === null ? {} : { night_lights: year },
    analytics: null,
  }) as unknown as DashboardResponse;

describe("couche luminosité nocturne", () => {
  it("shows the raw value, its source and year, on a log scale when the spread is large", () => {
    const layer = nightLightsLayer([lightRow("A", 0.4), lightRow("B", 4), lightRow("C", 10)], false)!;
    expect(layer.kind).toBe("night_lights");
    expect(layer.ramp).toBe("night");
    expect(layer.scale).toBe("log");
    expect(layer.domain).toEqual([0.4, 10]);
    expect(layer.value("B")).toBe(4);
    expect(layer.text("A")).toBe("0,40");
    expect(layer.text("C")).toBe("10,0");
    expect(layer.title).toContain("2023");
    expect(layer.source).toBe("Source : VIIRS-TEST, année 2023.");
    expect(layer.note).toContain("Pas encore intégrée au Pulse Score");
    // Log : 2 est au milieu en facteur (0,4 × 5 = 2, 2 × 5 = 10), donc classe centrale ; en linéaire ce serait la 1re.
    expect(layerStep(layer, 2)).toBe(2);
    expect(layerStep({ ...layer, scale: "linear" }, 2)).toBe(0);
    expect(layerStep(layer, 0.4)).toBe(0);
    expect(layerStep(layer, 10)).toBe(4);
    const [low, high] = legendBounds(layer, 0);
    expect(low).toBeCloseTo(0.4);
    expect(high / low).toBeCloseTo(Math.pow(25, 1 / 5));
  });

  it("never turns a missing radiance into zero and counts the territories covered", () => {
    const layer = nightLightsLayer([lightRow("A", 1), lightRow("B", null), lightRow("C", 2)], null)!;
    expect(layer.value("B")).toBeNull();
    expect(layer.text("B")).toBeNull();
    expect(layerColor(layer, layer.value("B"))).toBe("url(#map-missing)");
    expect(layer.scale).toBe("linear");
    expect(layer.source).toContain("2 territoires sur 3 renseignés");
    expect(layer.note).not.toContain("Pulse Score");
  });

  it("is not offered when no territory has a radiance", () => {
    expect(nightLightsLayer([lightRow("A", null), lightRow("B", null)], null)).toBeNull();
  });

  it("reads from the engine whether the radiance is in the index", () => {
    const summary = (meta: object, keys: string[]) =>
      ({ available: true, engine_meta: { missing_indicators: [], excluded_indicators: {}, ...meta }, methodology: { indicators: keys.map((key) => ({ key })) } }) as unknown as AnalyticsSummaryResponse;
    expect(indicatorInIndex(summary({ missing_indicators: ["night_lights"] }, ["night_lights"]), "night_lights")).toBe(false);
    expect(indicatorInIndex(summary({ excluded_indicators: { night_lights: "1/8" } }, ["night_lights"]), "night_lights")).toBe(false);
    expect(indicatorInIndex(summary({}, ["night_lights"]), "night_lights")).toBe(true);
    expect(indicatorInIndex(summary({}, []), "night_lights")).toBeNull();
    expect(indicatorInIndex(null, "night_lights")).toBeNull();
  });
});
