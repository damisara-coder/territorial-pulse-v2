import { describe, expect, it } from "vitest";

import { ApiError } from "../services/apiClient";
import { presentError } from "./errorMessages";

describe("presentError", () => {
  it("explains a missing API server and allows retry", () => {
    const view = presentError(new ApiError("network", "injoignable"));
    expect(view.title).toBe("Serveur injoignable");
    expect(view.retryable).toBe(true);
  });

  it("lists available years", () => {
    const view = presentError(
      new ApiError("http", "x", { status: 404, code: "year_not_available", details: { years_available: [2023, 2024] } }),
    );
    expect(view.message).toContain("2023, 2024");
    expect(view.retryable).toBe(false);
    expect(view.technical).toContain("HTTP 404");
  });

  it("lists unknown territories", () => {
    const view = presentError(
      new ApiError("http", "x", { status: 404, code: "territory_not_found", details: { unknown_ids: ["XXX-99"] } }),
    );
    expect(view.message).toContain("XXX-99");
  });

  it("falls back on the server message for an unknown code", () => {
    const view = presentError(new ApiError("http", "Message serveur.", { status: 409, code: "conflict" }));
    expect(view.message).toBe("Message serveur.");
    expect(view.retryable).toBe(false);
  });

  it("handles non-API errors", () => {
    expect(presentError(new Error("boom")).title).toBe("Erreur inattendue");
  });
});
