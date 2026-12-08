import { describe, expect, it } from "vitest";

import { slugify, toCsv } from "./export";

describe("export CSV", () => {
  it("writes French Excel CSV and keeps missing values empty, never zero", () => {
    const csv = toCsv(["Territoire", "Pulse Score", "Tourisme"], [["Tanger-Assilah", 88.7, null], ['Nom "spécial"; ok', 0, "n.m."]]);
    expect(csv).toBe('﻿Territoire;Pulse Score;Tourisme\r\nTanger-Assilah;88,7;\r\n"Nom ""spécial""; ok";0;n.m.\r\n');
  });

  it("builds file names", () => {
    expect(slugify("Classement des territoires — Pulse Score")).toBe("classement-des-territoires-pulse-score");
  });
});
