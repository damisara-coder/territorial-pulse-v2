import { describe, expect, it } from "vitest";

import { kmPerLonDegree, largestPolygon, niceScaleKm, rewindGeometry, signedArea } from "./geo";

const ccw = [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]];
const cw = [...ccw].reverse();

describe("orientation des polygones pour d3-geo", () => {
  it("measures ring orientation", () => {
    expect(signedArea(ccw)).toBeGreaterThan(0);
    expect(signedArea(cw)).toBeLessThan(0);
  });

  it("makes exterior rings clockwise without changing coordinates", () => {
    const polygon = rewindGeometry({ type: "Polygon", coordinates: [ccw] });
    expect(polygon.coordinates).toEqual([cw]);
    const already = rewindGeometry({ type: "Polygon", coordinates: [cw] });
    expect(already.coordinates).toEqual([cw]);
  });

  it("handles holes and multipolygons", () => {
    const withHole = rewindGeometry({ type: "Polygon", coordinates: [ccw, cw] });
    expect(withHole.coordinates).toEqual([cw, ccw]);
    const multi = rewindGeometry({ type: "MultiPolygon", coordinates: [[ccw], [cw]] });
    expect(multi.coordinates).toEqual([[cw], [cw]]);
  });
});

describe("étiquettes et échelle de la carte", () => {
  it("labels the main polygon of a multipolygon, not an islet", () => {
    const islet = [[10, 10], [10.1, 10], [10.1, 10.1], [10, 10.1], [10, 10]];
    const main = [[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]];
    expect(largestPolygon({ type: "MultiPolygon", coordinates: [[islet], [main]] })?.coordinates).toEqual([main]);
    expect(largestPolygon({ type: "Polygon", coordinates: [main] })?.coordinates).toEqual([main]);
    expect(largestPolygon({ type: "Point", coordinates: [0, 0] })).toBeNull();
  });

  it("picks a round scale-bar length that fits", () => {
    expect(niceScaleKm(2)).toEqual({ km: 50, px: 100 });
    expect(niceScaleKm(10)).toEqual({ km: 10, px: 100 });
    expect(niceScaleKm(0)).toBeNull();
    expect(kmPerLonDegree(0)).toBeCloseTo(111.32, 2);
    expect(kmPerLonDegree(35)).toBeCloseTo(91.19, 1);
  });
});
