import { describe, expect, it } from "vitest";

import type { DashboardResponse, StressTest } from "../types/contracts";
import {
  componentMatrix,
  exposureMatrix,
  filterByProfile,
  getVariable,
  hypothesisShare,
  isVariableUsable,
  profileGroups,
  readExposure,
  readInvestment,
  readLever,
  variableCoverage,
} from "./engine";

/** Réponse minimale au format de l'API, construite pour le test (pas une donnée affichée). */
function row(id: string, overrides: Partial<NonNullable<DashboardResponse["analytics"]>> = {}, extra: Record<string, unknown> = {}): DashboardResponse {
  return {
    territory: { territory_id: id, region: "R", territory_name: `T ${id}`, admin_code: null, year: 2024 },
    indicators: { unemployment_rate: 10, population: 1000, tourism_activity: null },
    sources: {},
    indicator_years: {},
    rank: null,
    meta: {} as DashboardResponse["meta"],
    analytics: {
      territory_id: id,
      pulse_score: 50,
      scores: { employment: 40, business: 60, tourism: null },
      trend: null,
      recommendations: [],
      period: "2024",
      coverage: 0.55,
      reliable: false,
      rank: 1,
      rank_interval: [1, 2],
      typology: "Pôles",
      narrative: null,
      ...overrides,
      ...extra,
    },
  };
}

const exposure = {
  geopolitical_exposure: {
    losses: { euro_recession: -4.31, border_closure: -4.02, bad: "x" },
    resilience: 82.6,
    profile: "Fort mais exposé",
    mean_loss: -2.93,
    worst_scenario_label: "Crise diplomatique",
    worst_loss: -4.69,
    main_exposure_label: "Crédit bancaire",
  },
  investment_priority: { priority_index: 25.6, priority_rank: 7, quadrant: "Moteur à consolider", need: 11.3 },
  lever_to_gain_5pts: { reachable: true, message: "Il faudrait +9 %." },
};

describe("lecture des champs du moteur", () => {
  it("reads exposure, investment and lever without inventing values", () => {
    const r = row("A", {}, exposure);
    expect(readExposure(r.analytics)).toEqual({
      losses: { euro_recession: -4.31, border_closure: -4.02 },
      resilience: 82.6,
      profile: "Fort mais exposé",
      meanLoss: -2.93,
      worstLabel: "Crise diplomatique",
      worstLoss: -4.69,
      mainExposureLabel: "Crédit bancaire",
    });
    expect(readInvestment(r.analytics)).toEqual({ priorityIndex: 25.6, priorityRank: 7, quadrant: "Moteur à consolider", need: 11.3 });
    expect(readLever(r.analytics)).toEqual({ reachable: true, message: "Il faudrait +9 %." });
  });

  it("returns null when the engine did not provide the block", () => {
    const r = row("A");
    expect(readExposure(r.analytics)).toBeNull();
    expect(readInvestment(r.analytics)).toBeNull();
    expect(readLever(null)).toBeNull();
  });
});

describe("profils et variables", () => {
  const rows = [row("A"), row("B"), row("C", { typology: "Profil unique" })];

  it("groups territories by engine profile, largest first", () => {
    expect(profileGroups(rows)).toEqual([
      { name: "Pôles", territoryIds: ["A", "B"] },
      { name: "Profil unique", territoryIds: ["C"] },
    ]);
    expect(filterByProfile(rows, "Profil unique").map((r) => r.territory.territory_id)).toEqual(["C"]);
    expect(filterByProfile(rows, null)).toHaveLength(3);
  });

  it("reports coverage and refuses unmeasured axes", () => {
    const tourism = getVariable("score_tourism");
    const pulse = getVariable("pulse_score");
    expect(tourism && variableCoverage(tourism, rows)).toBe(0);
    expect(tourism && isVariableUsable(tourism, rows)).toBe(false);
    expect(pulse && isVariableUsable(pulse, rows)).toBe(true);
  });
});

describe("matrices de la heatmap", () => {
  it("orders components by engine weight and keeps nulls", () => {
    const matrix = componentMatrix([row("A")], { business: 0.25, employment: 0.3, tourism: 0.2 });
    expect(matrix.columns.map((c) => c.key)).toEqual(["employment", "business", "tourism"]);
    expect(matrix.columns[0]?.note).toBe("poids 30 %");
    expect(matrix.rows[0]?.values).toEqual([40, 60, null]);
  });

  it("builds the stress-test matrix from engine scenarios", () => {
    const stress = {
      scenarios: { euro_recession: { label: "Récession en zone euro" }, budget_cut: { label: "Coupe budgétaire" } },
      calibration: { eu_demand: { status: "mesuré (proxy)" }, credit: { status: "hypothèse" }, border: { status: "hypothèse" } },
    } as unknown as StressTest;
    const matrix = exposureMatrix([row("A", {}, exposure)], stress);
    // « Coupe budgétaire » n'a aucune perte calculée pour ce panel : retirée et signalée.
    expect(matrix.columns.map((c) => c.label)).toEqual(["Récession en zone euro"]);
    expect(matrix.excluded).toEqual(["Coupe budgétaire"]);
    expect(matrix.rows[0]?.values).toEqual([-4.31]);
    expect(hypothesisShare(stress)).toEqual({ hypotheses: 2, total: 3 });
  });
});
