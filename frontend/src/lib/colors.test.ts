import { describe, expect, it } from "vitest";

import { seqColor, stepBounds, stepOf, textOnStep } from "./colors";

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
