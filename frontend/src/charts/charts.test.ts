import { describe, expect, it } from "vitest";

import { wrapLabel } from "./RadarChart";

describe("libellés du radar", () => {
  it("wraps long labels on two lines at most", () => {
    expect(wrapLabel("Récession en zone euro")).toEqual(["Récession en zone", "euro"]);
    expect(wrapLabel("Crise diplomatique avec l'Espagne")).toEqual(["Crise diplomatique", "avec l'Espagne"]);
    expect(wrapLabel("Court")).toEqual(["Court"]);
    const long = wrapLabel("Nearshoring européen et Maghreb industriel en très forte croissance");
    expect(long).toHaveLength(2);
    expect(long[1]?.endsWith("…")).toBe(true);
    expect(wrapLabel("Récession en zone euro", 11, 3)).toEqual(["Récession", "en zone", "euro"]);
  });
});
