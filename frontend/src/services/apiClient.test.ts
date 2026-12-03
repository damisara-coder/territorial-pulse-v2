import { describe, expect, it } from "vitest";

import { ApiError, createApiClient, isAbortError } from "./apiClient";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

describe("createApiClient", () => {
  it("builds URLs and drops empty query values", () => {
    const client = createApiClient({ baseUrl: "http://api.test/" });
    expect(client.buildUrl("/api/ranking", { region: "Tanger-Tétouan-Al Hoceïma", year: 2024, limit: undefined, x: "" })).toBe(
      "http://api.test/api/ranking?region=Tanger-T%C3%A9touan-Al+Hoce%C3%AFma&year=2024",
    );
    expect(client.buildUrl("/api/health")).toBe("http://api.test/api/health");
  });

  it("returns the JSON body on success", async () => {
    let requested = "";
    const client = createApiClient({
      fetchImpl: async (input) => {
        requested = String(input);
        return jsonResponse({ status: "ok" });
      },
    });
    await expect(client.get("/api/health")).resolves.toEqual({ status: "ok" });
    expect(requested).toBe("/api/health");
  });

  it("turns the API error format into a typed ApiError", async () => {
    const client = createApiClient({
      fetchImpl: async () =>
        jsonResponse({ error: { code: "territory_not_found", message: "Territoire inconnu : X.", details: { territory_id: "X" } } }, 404),
    });
    const error = await client.get("/api/dashboard/X").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ kind: "http", status: 404, code: "territory_not_found", details: { territory_id: "X" } });
  });

  it("handles a non-standard HTTP error body", async () => {
    const client = createApiClient({ fetchImpl: async () => jsonResponse({ detail: "oops" }, 502) });
    await expect(client.get("/api/x")).rejects.toMatchObject({ kind: "http", status: 502, code: "http_error" });
  });

  it("reports network failures", async () => {
    const client = createApiClient({
      fetchImpl: async () => {
        throw new TypeError("Failed to fetch");
      },
    });
    await expect(client.get("/api/health")).rejects.toMatchObject({ kind: "network", code: "network" });
  });

  it("reports a non-JSON response", async () => {
    const client = createApiClient({ fetchImpl: async () => new Response("<html>", { status: 200 }) });
    await expect(client.get("/api/health")).rejects.toMatchObject({ kind: "invalid_response" });
  });

  it("reports a timeout", async () => {
    const client = createApiClient({
      fetchImpl: (_input, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
        }),
    });
    await expect(client.get("/api/health", { timeoutMs: 10 })).rejects.toMatchObject({ kind: "timeout" });
  });

  it("propagates a caller cancellation as AbortError, not as an ApiError", async () => {
    const controller = new AbortController();
    const client = createApiClient({
      fetchImpl: (_input, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
        }),
    });
    const pending = client.get("/api/health", { signal: controller.signal });
    controller.abort();
    const error = await pending.catch((e: unknown) => e);
    expect(isAbortError(error)).toBe(true);
  });
});
