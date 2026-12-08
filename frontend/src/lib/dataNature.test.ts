import { describe, expect, it } from "vitest";

import type { DataNature, SourceStatus } from "../types/contracts";
import { summarizeDataNature } from "./dataNature";

function source(nature: DataNature | null, available = true): SourceStatus {
  return {
    available,
    nature: available ? nature : null,
    is_mock: nature === "real" ? false : nature === null || nature === "undeclared" ? null : true,
    warning: null,
    generated_at: null,
    file: "x.json",
    error: available ? null : "data_source_unavailable: absent",
  };
}

describe("summarizeDataNature", () => {
  it("labels development fixtures explicitly", () => {
    const summary = summarizeDataNature(source("dev_fixture"), source("dev_fixture"));
    expect(summary.level).toBe("fictive");
    expect(summary.label).toBe("Données fictives — développement");
    expect(summary.showWarningStrip).toBe(true);
  });

  it("labels team mock data as fictive", () => {
    const summary = summarizeDataNature(source("mock"), source("dev_fixture"));
    expect(summary.level).toBe("fictive");
    expect(summary.label).toBe("Données fictives");
  });

  it("never calls real indicators with fictive analytics « real »", () => {
    const summary = summarizeDataNature(source("real"), source("dev_fixture"));
    expect(summary.level).toBe("mixed");
    expect(summary.label).toBe("Analyses fictives");
    expect(summary.showWarningStrip).toBe(true);
  });

  it("flags undeclared data", () => {
    const summary = summarizeDataNature(source("real"), source("undeclared"));
    expect(summary.level).toBe("undeclared");
    expect(summary.showWarningStrip).toBe(true);
  });

  it("reports real data only when both available sources are real", () => {
    expect(summarizeDataNature(source("real"), source("real")).level).toBe("real");
    const noAnalytics = summarizeDataNature(source("real"), source(null, false));
    expect(noAnalytics.level).toBe("real");
    expect(noAnalytics.label).toBe("Données réelles, analyses indisponibles");
    expect(noAnalytics.showWarningStrip).toBe(false);
  });

  it("reports unavailable territorial data", () => {
    const summary = summarizeDataNature(source(null, false), source("dev_fixture"));
    expect(summary.level).toBe("unavailable");
    expect(summary.label).toBe("Données indisponibles");
  });
});
