import { describe, expect, it } from "vitest";

import { divergingFill, logStepBounds, logStepOf, lossColor, nightColor, rampColor, seqColor, stepBounds, stepOf, textOnStep } from "./colors";

describe("échelles de couleur", () => {
  it("bins values into 5 steps within the domain", () => {
    expect(stepOf(0, [0, 100])).toBe(0);
    expect(stepOf(19.9, [0, 100])).toBe(0);
    expect(stepOf(55, [0, 100])).toBe(2);
    expect(stepOf(100, [0, 100])).toBe(4);
    expect(stepOf(140, [0, 100])).toBe(4);
    expect(stepBounds(2, [0, 100])).toEqual([40, 60]);
  });

  it("uses validated tokens and readable text", () => {
    expect(seqColor(4)).toBe("var(--color-seq-5)");
    expect(textOnStep(0)).toBe("var(--color-on-strong)");
    expect(textOnStep(3)).toBe("var(--color-on-bright)");
  });
});

describe("pertes et gains du crash-test", () => {
  it("colours a loss in coral and a gain in teal, by magnitude", () => {
    expect(divergingFill(-25, 25)).toEqual({ background: "var(--color-loss-5)", color: "var(--color-on-bright)", step: 4 });
    expect(divergingFill(-1, 25)).toEqual({ background: "var(--color-loss-1)", color: "var(--color-on-strong)", step: 0 });
    expect(divergingFill(5.5, 25)).toMatchObject({ background: "var(--color-seq-2)", step: 1 });
    expect(lossColor(9)).toBe("var(--color-loss-5)");
    expect(rampColor("exp", 0)).toBe("var(--color-exp-1)");
  });

  it("keeps an exact zero neutral (no shock felt), never coloured as a loss", () => {
    expect(divergingFill(0, 25)).toEqual({ background: "var(--color-surface-3)", color: "var(--color-ink-2)", step: null });
  });
});

describe("rampe nuit et classes logarithmiques", () => {
  it("maps the night ramp and its text colours", () => {
    expect(nightColor(0)).toBe("var(--color-night-1)");
    expect(rampColor("night", 9)).toBe("var(--color-night-5)");
    expect(textOnStep(0, "night")).toBe("var(--color-on-strong)");
    expect(textOnStep(1, "night")).toBe("var(--color-on-bright)");
  });

  it("splits a skewed positive range into equal factors", () => {
    expect(logStepOf(1, [1, 100000])).toBe(0);
    expect(logStepOf(100, [1, 100000])).toBe(2);
    expect(logStepOf(100000, [1, 100000])).toBe(4);
    const [low, high] = logStepBounds(1, [1, 100000]);
    expect(low).toBeCloseTo(10);
    expect(high).toBeCloseTo(100);
  });
});
