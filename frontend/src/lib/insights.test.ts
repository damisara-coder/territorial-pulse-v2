import { describe, expect, it } from "vitest";

import type { AnalyticsResult, AnalyticsSummaryResponse, RankingItem, Recommendation } from "../types/contracts";
import { buildPresentationSteps, byPriority, compareInsights, componentExtremes, measuredComponents, neighbors } from "./insights";

/** Valeurs construites pour le test (pas des données affichées). */
function analytics(score: number, scores: Record<string, number | null>, interval: number[] | null): AnalyticsResult {
  return {
    territory_id: "x",
    pulse_score: score,
    scores,
    trend: null,
    recommendations: [],
    period: "2024",
    coverage: 0.55,
    reliable: false,
    rank: 1,
    rank_interval: interval,
    typology: null,
    narrative: null,
  };
}
const weights = { employment: 0.3, business: 0.25, tourism: 0.2 };

describe("navigation entre territoires", () => {
  it("cycles through the ranking order", () => {
    expect(neighbors(["A", "B", "C"], "A")).toEqual({ prev: "C", next: "B", index: 0 });
    expect(neighbors(["A", "B", "C"], "C")).toEqual({ prev: "B", next: "A", index: 2 });
    expect(neighbors(["A"], "A")).toEqual({ prev: null, next: null, index: 0 });
    expect(neighbors(["A", "B"], "Z").index).toBe(-1);
  });
});

describe("composantes mesurées", () => {
  it("never treats an unmeasured component as zero", () => {
    const measured = measuredComponents({ employment: 40, business: 60, tourism: null }, weights);
    expect(measured.map((c) => c.key)).toEqual(["business", "employment"]);
    expect(componentExtremes({ employment: 40, business: 60, tourism: null }, weights)).toMatchObject({
      strongest: { key: "business", score: 60, weight: 0.25 },
      weakest: { key: "employment", score: 40, weight: 0.3 },
    });
    expect(componentExtremes({ employment: 40, tourism: null }, weights)).toBeNull();
  });

  it("orders recommendations by priority", () => {
    const rec = (title: string, priority: string | null) => ({ title, priority }) as Recommendation;
    expect(byPriority([rec("b", "low"), rec("x", null), rec("a", "high"), rec("m", "medium")]).map((r) => r.title)).toEqual(["a", "m", "b", "x"]);
  });
});

describe("comparaison", () => {
  const subjects = [
    { id: "A", name: "Alpha", analytics: analytics(80, { employment: 90, business: 50, tourism: null }, [1, 2]) },
    { id: "B", name: "Beta", analytics: analytics(55, { employment: 30, business: 70, tourism: 40 }, [2, 4]) },
  ];

  it("measures gaps only on components measured everywhere", () => {
    const insights = compareInsights(subjects, weights);
    expect(insights.scoreGap).toEqual({ gap: 25, leader: "Alpha", laggard: "Beta" });
    expect(insights.ranksOverlap).toBe(true);
    expect(insights.componentGaps.map((g) => [g.key, g.gap, g.leader, g.laggard])).toEqual([
      ["employment", 60, "Alpha", "Beta"],
      ["business", 20, "Beta", "Alpha"],
    ]);
    expect(insights.notComparable).toEqual(["Activité touristique"]);
  });

  it("detects separated rank intervals", () => {
    const separated = [subjects[0]!, { ...subjects[1]!, analytics: analytics(30, { employment: 10, business: 10 }, [5, 8]) }];
    expect(compareInsights(separated, weights).ranksOverlap).toBe(false);
  });
});

describe("parcours de présentation", () => {
  const item = (position: number, id: string, score: number, interval: number[]): RankingItem => ({
    position,
    territory_id: id,
    territory_name: `T${id}`,
    region: "R",
    pulse_score: score,
    trend: null,
    rank_interval: interval,
  });
  const ranking = [item(1, "A", 88.7, [1, 1]), item(2, "B", 58.4, [2, 4]), item(3, "C", 18, [3, 3])];
  const summary = { region_summary: { regional_tpi: 51.5, spread_top_bottom: 70.7 } } as unknown as AnalyticsSummaryResponse;

  it("builds the tour from the ranking and the engine summary", () => {
    const steps = buildPresentationSteps(ranking, summary, 4);
    expect(steps.map((s) => s.id)).toEqual(["region", "leader", "fragile", "sheet", "compare", "profiles", "decisions"]);
    expect(steps[0]?.text).toContain("51,5 / 100");
    expect(steps[1]).toMatchObject({ title: "En tête : TA", to: "/?t=A", anchor: "exploration" });
    expect(steps[1]?.text).toContain("rang stable");
    expect(steps[2]?.text).toContain("3e sur 3");
    expect(steps[4]?.to).toBe("/comparer?ids=A,B,C&t=A");
    expect(steps[6]?.text).toContain("4 recommandations de priorité haute");
  });

  it("adds a crash-test step built from the engine's stress test", () => {
    const withStress = {
      ...summary,
      stress_test: {
        headline: "TB est le territoire le plus exposé.",
        scenarios: { closure: { positive: false }, boom: { positive: true } },
        territories: {
          A: { territory_name: "TA", mean_loss: -1, resilience: 100, profile: "p", worst_scenario: "boom", worst_scenario_label: "", worst_loss: -1 },
          B: { territory_name: "TB", mean_loss: -9.5, resilience: 0, profile: "p", worst_scenario: "closure", worst_scenario_label: "", worst_loss: -25 },
        },
      },
    } as unknown as AnalyticsSummaryResponse;
    const steps = buildPresentationSteps(ranking, withStress, 4);
    const crash = steps.find((s) => s.id === "crash");
    expect(steps.map((s) => s.id)).toEqual(["region", "leader", "fragile", "sheet", "compare", "crash", "profiles", "decisions"]);
    expect(crash).toMatchObject({ to: "/crash-test?scenario=closure&t=B", anchor: "comparateur" });
    expect(crash?.text).toContain("TB est le territoire le plus exposé.");
    expect(crash?.text).toContain("2 scénarios simulés par le moteur, dont 1 favorable");
  });

  it("stays truthful when data is missing", () => {
    const steps = buildPresentationSteps([], null, null);
    expect(steps.map((s) => s.id)).toEqual(["region", "profiles", "decisions"]);
    expect(steps[0]?.text).toContain("0 territoires");
  });
});
