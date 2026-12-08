import { describe, expect, it } from "vitest";

import { describeVintage, vintageLabel, vintageNeedsAttention } from "./records";

describe("describeVintage (contrat de données, indicator_years)", () => {
  it("has nothing to show for a missing value", () => {
    const vintage = describeVintage(null, null, 2024);
    expect(vintage.kind).toBe("missing");
    expect(vintageLabel(vintage)).toBeNull();
  });

  it("labels a value of the reference year", () => {
    const vintage = describeVintage(15.3, 2024, 2024);
    expect(vintage).toEqual({ kind: "current", year: 2024 });
    expect(vintageNeedsAttention(vintage)).toBe(false);
  });

  it("never presents an older value as recent", () => {
    const vintage = describeVintage(1451707, 2019, 2024);
    expect(vintage).toEqual({ kind: "older", year: 2019, referenceYear: 2024 });
    expect(vintageNeedsAttention(vintage)).toBe(true);
    expect(vintageLabel(vintage)).toBe("Valeur de 2019, antérieure à 2024");
  });

  it("does not assume the reference year when the vintage is unknown", () => {
    const vintage = describeVintage(42, undefined, 2024);
    expect(vintage.kind).toBe("unknown");
    expect(vintageNeedsAttention(vintage)).toBe(true);
    expect(vintageLabel(vintage)).toBe("Année de la valeur non précisée");
  });

  it("flags a value dated after the reference year", () => {
    const vintage = describeVintage(1, 2025, 2024);
    expect(vintage.kind).toBe("later");
    expect(vintageNeedsAttention(vintage)).toBe(true);
  });

  it("treats zero as a measured value, not as missing", () => {
    expect(describeVintage(0, 2024, 2024).kind).toBe("current");
  });
});
