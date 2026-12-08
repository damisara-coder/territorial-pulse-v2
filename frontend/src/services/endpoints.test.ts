import { describe, expect, it } from "vitest";

import { createApiClient } from "./apiClient";
import { createEndpoints } from "./endpoints";

describe("endpoints", () => {
  const calls: string[] = [];
  const client = createApiClient({
    fetchImpl: async (input) => {
      calls.push(String(input));
      return new Response("{}", { status: 200 });
    },
  });
  const endpoints = createEndpoints(client);

  it("maps every endpoint of the API contract", () => {
    expect(endpoints.health().key).toBe("/api/health");
    expect(endpoints.regions().key).toBe("/api/regions");
    expect(endpoints.territories({ year: 2024 }).key).toBe("/api/territories?year=2024");
    expect(endpoints.dashboard("TNG-01").key).toBe("/api/dashboard/TNG-01");
    expect(endpoints.dashboard("TNG-01", { year: 2023 }).key).toBe("/api/dashboard/TNG-01?year=2023");
    expect(endpoints.indicators("TNG-01").key).toBe("/api/indicators/TNG-01");
    expect(endpoints.ranking({ limit: 3 }).key).toBe("/api/ranking?limit=3");
    expect(endpoints.compare(["TNG-01", "TNG-03"]).key).toBe("/api/compare?ids=TNG-01%2CTNG-03");
    expect(endpoints.recommendations("TNG-05").key).toBe("/api/recommendations/TNG-05");
    expect(endpoints.recommendationsList({ priority: "high" }).key).toBe("/api/recommendations?priority=high");
    expect(endpoints.analyticsSummary().key).toBe("/api/analytics/summary");
    expect(endpoints.geoTerritories().key).toBe("/api/geo/territories");
    expect(endpoints.panel(["TNG-01", "TNG-02"]).key).toBe("panel:TNG-01,TNG-02");
  });

  it("encodes path segments", () => {
    expect(endpoints.dashboard("A/B C").key).toBe("/api/dashboard/A%2FB%20C");
  });

  it("loads the panel from the existing dashboard endpoint", async () => {
    calls.length = 0;
    await endpoints.panel(["TNG-01", "TNG-02"]).run();
    expect(calls).toEqual(["/api/dashboard/TNG-01", "/api/dashboard/TNG-02"]);
  });

  it("calls the same URL as its cache key", async () => {
    const query = endpoints.ranking({ year: 2024 });
    await query.run();
    expect(calls.at(-1)).toBe(query.key);
  });
});
