import { describe, expect, it } from "vitest";

import { formatDate, formatNumber, formatPercent, formatRank, formatScore, formatSigned } from "./format";

const NBSP = " ";
const NNBSP = " ";
const normalize = (value: string | null) => value?.replaceAll(NNBSP, " ").replaceAll(NBSP, " ") ?? null;

describe("format", () => {
  it("never turns a missing value into zero", () => {
    for (const fn of [formatNumber, formatPercent, formatSigned, formatScore]) {
      expect(fn(null)).toBeNull();
      expect(fn(undefined)).toBeNull();
      expect(fn(Number.NaN)).toBeNull();
    }
    expect(formatNumber(0)).toBe("0");
  });

  it("formats numbers the French way", () => {
    expect(normalize(formatNumber(1487236))).toBe("1 487 236");
    expect(normalize(formatPercent(15.3))).toBe("15,3 %");
  });

  it("uses a real minus sign for negative variations", () => {
    expect(formatSigned(3.5)).toBe("+3,5");
    expect(formatSigned(-1.9)).toBe("−1,9");
    expect(formatSigned(0)).toBe("0,0");
  });

  it("keeps integer scores without decimals", () => {
    expect(formatScore(72)).toBe("72");
    expect(formatScore(72.46)).toBe("72,5");
  });

  it("formats dates and rejects invalid ones", () => {
    expect(formatDate("2026-12-02T15:15:13+00:00")).toMatch(/2 déc\.? 2026/);
    expect(formatDate("pas une date")).toBeNull();
    expect(formatDate(null)).toBeNull();
  });

  it("writes French ordinals", () => {
    expect(formatRank(1)).toBe("1er");
    expect(formatRank(3)).toBe("3e");
  });
});
