import { describe, expect, it } from "vitest";

import type { DashboardResponse, StressTest } from "../types/contracts";
import { exposureLayer, layerColor, layerStep, pulseLayer, resilienceLayer, scenarioLayer } from "./mapLayers";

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
