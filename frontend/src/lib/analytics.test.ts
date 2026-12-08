import { describe, expect, it } from "vitest";

import { componentRows, describeEvidence, formatCoverage, formatRankInterval, reliabilityNotice, unavailableCapabilities } from "./analytics";
import { presentTrend } from "./indicatorCatalog";

describe("résultats du moteur d'analyse", () => {
  it("formats coverage", () => {
    expect(formatCoverage(0.55)).toBe("55 %");
    expect(formatCoverage(null)).toBeNull();
  });

  it("warns only when the engine says the index is not reliable", () => {
    expect(reliabilityNotice({ reliable: false, coverage: 0.55 })).toBe(
      "Indice partiel : 55 % du poids repose sur des données mesurées.",
    );
    expect(reliabilityNotice({ reliable: true, coverage: 1 })).toBeNull();
    expect(reliabilityNotice({ reliable: null, coverage: null })).toBeNull();
  });

  it("describes rank intervals", () => {
    expect(formatRankInterval([2, 4])).toBe("rang possible : 2 à 4");
    expect(formatRankInterval([1, 1])).toBe("rang stable quels que soient les poids");
    expect(formatRankInterval(null)).toBeNull();
  });

  it("describes evidence objects without inventing values", () => {
    expect(describeEvidence({ pulse_score: 88.7, tpi_change_12m: null })).toEqual([
      { label: "Pulse Score", value: "88,7" },
      { label: "Évolution du Pulse Score sur 12 mois", value: "non disponible" },
    ]);
    expect(describeEvidence({ employment: 30, tourism_potential: true })).toEqual([
      { label: "Emploi", value: "30" },
      { label: "Potentiel touristique identifié", value: "oui" },
    ]);
    expect(describeEvidence(["unemployment_rate"])).toEqual([{ label: "Taux de chômage (recensement)", value: "" }]);
    expect(describeEvidence(null)).toEqual([]);
  });

  it("orders components by engine weight and keeps unmeasured ones", () => {
    const rows = componentRows(
      { employment: 88.8, business: 88.6, tourism: null, web: null },
      { employment: 0.3, business: 0.25, tourism: 0.2, night_lights: 0.15, web: 0.1 },
    );
    expect(rows.map((r) => r.key)).toEqual(["employment", "business", "tourism", "night_lights", "web"]);
    expect(rows[3]).toEqual({ key: "night_lights", label: "Luminosité nocturne", score: null, weight: 0.15 });
    expect(componentRows({ b: 1, a: 2 }, null).map((r) => r.key)).toEqual(["b", "a"]);
  });

  it("lists unavailable analyses", () => {
    expect(unavailableCapabilities({ ranking: true, trends: false, nowcast: false })).toEqual([
      "Tendances",
      "Estimation en temps réel du chômage (nowcast)",
    ]);
  });
});

describe("presentTrend", () => {
  it("never shows a trend that was not computed as stable", () => {
    const trend = presentTrend({ direction: "stable", variation: null });
    expect(trend.label).toBe("Tendance non calculable");
    expect(trend.computed).toBe(false);
  });

  it("shows a computed trend", () => {
    expect(presentTrend({ direction: "improving", variation: 3.5 })).toMatchObject({ label: "En amélioration", computed: true });
    expect(presentTrend({ direction: "stable", variation: 0.4 })).toMatchObject({ label: "Stable", computed: true });
  });
});
