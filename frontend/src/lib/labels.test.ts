import { describe, expect, it } from "vitest";

import { calloutEnd, labelBox, placeLabels, type LabelCandidate } from "./labels";

const label = (id: string, x: number, y: number, extra: Partial<LabelCandidate> = {}): LabelCandidate => ({
  id,
  x,
  y,
  width: 60,
  priority: 1,
  small: false,
  direction: [0, -1],
  ...extra,
});
const bounds = { width: 400, height: 300 };

describe("placement des étiquettes", () => {
  it("keeps labels on their anchor when there is room", () => {
    const placed = placeLabels([label("a", 100, 100), label("b", 300, 200)], bounds);
    expect(placed.map((p) => [p.id, p.x, p.y, p.callout])).toEqual([
      ["a", 100, 100, false],
      ["b", 300, 200, false],
    ]);
  });

  it("moves the lower-priority label out of the way instead of overlapping", () => {
    const placed = placeLabels([label("big", 200, 150, { priority: 5 }), label("small", 210, 155, { priority: 1 })], bounds);
    const big = placed.find((p) => p.id === "big");
    const small = placed.find((p) => p.id === "small");
    expect(big?.callout).toBe(false);
    expect(small?.callout).toBe(true);
    const a = labelBox(big?.x ?? 0, big?.y ?? 0, 60);
    const b = labelBox(small?.x ?? 0, small?.y ?? 0, 60);
    expect(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top).toBe(true);
  });

  it("sends small territories outside, in their preferred direction when free", () => {
    const [placed] = placeLabels([label("m", 200, 150, { small: true, direction: [1, 0] })], bounds, { callout: 50 });
    expect(placed?.callout).toBe(true);
    expect(placed?.x).toBeCloseTo(250, 5);
    expect(placed?.y).toBeCloseTo(150, 5);
  });

  it("drops an optional label with no room but always keeps a required one", () => {
    const crowd = Array.from({ length: 40 }, (_, i) => label(`c${i}`, 20 + (i % 8) * 50, 20 + Math.floor(i / 8) * 60, { priority: 10 }));
    const optional = placeLabels([...crowd, label("x", 200, 150, { priority: 0 })], bounds);
    expect(optional.some((p) => p.id === "x")).toBe(false);
    const required = placeLabels([...crowd, label("x", 200, 150, { priority: 0, required: true })], bounds);
    expect(required.some((p) => p.id === "x")).toBe(true);
  });

  it("ends the callout on the label edge", () => {
    const box = labelBox(100, 100, 60); // 70..130 × 87..117
    const [x, y] = calloutEnd(100, 200, box);
    expect(x).toBeCloseTo(100, 5);
    expect(y).toBeCloseTo(117, 5);
  });
});

describe("placement de secours", () => {
  it("separates two labels whose points almost coincide at the bottom edge", () => {
    const candidate = (id: string, x: number, y: number) => ({ id, x: x + 40, y, width: 70, priority: 1, small: false, direction: [1, 0] as [number, number], required: true });
    const obstacles = [{ left: 300, right: 420, top: 255, bottom: 270 }, { left: 0, right: 140, top: 255, bottom: 270 }];
    const placed = placeLabels([candidate("a", 280, 262), candidate("b", 300, 266)], { width: 440, height: 280 }, { callout: 34, obstacles });
    expect(placed).toHaveLength(2);
    const [p, q] = placed.map((l) => labelBox(l.x, l.y, 70));
    const overlap = p!.left < q!.right && q!.left < p!.right && p!.top < q!.bottom && q!.top < p!.bottom;
    expect(overlap).toBe(false);
  });
});
