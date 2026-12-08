/**
 * Client HTTP centralisé de l'API Territorial Pulse.
 *
 * - Un seul point de sortie réseau pour tout le frontend.
 * - Toute erreur devient une ApiError typée (HTTP, réseau, délai, réponse illisible).
 * - Les erreurs HTTP de l'API suivent le format unique { error: { code, message, details } }.
 * - Une annulation demandée par l'appelant (changement de page) est renvoyée telle quelle
 *   (AbortError) : ce n'est pas une erreur à afficher.
 */

import type { ApiErrorBody } from "../types/contracts";

export type ApiErrorKind = "http" | "network" | "timeout" | "invalid_response";

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status: number | null;
  readonly code: string;
  readonly details: Record<string, unknown>;

  constructor(
    kind: ApiErrorKind,
    message: string,
    options: { status?: number | null; code?: string; details?: Record<string, unknown> } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = options.status ?? null;
    this.code = options.code ?? kind;
    this.details = options.details ?? {};
  }
}

export type QueryValue = string | number | boolean | null | undefined;
export type QueryParams = Record<string, QueryValue>;

export interface RequestOptions {
  query?: QueryParams;
  signal?: AbortSignal;
  timeoutMs?: number;
}

export interface ApiClient {
  buildUrl(path: string, query?: QueryParams): string;
  get<T>(path: string, options?: RequestOptions): Promise<T>;
}

const DEFAULT_TIMEOUT_MS = 15_000;

function isErrorBody(body: unknown): body is ApiErrorBody {
  if (typeof body !== "object" || body === null || !("error" in body)) return false;
  const error = (body as { error: unknown }).error;
  return typeof error === "object" && error !== null && "code" in error && "message" in error;
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

export function createApiClient(config: { baseUrl?: string; fetchImpl?: typeof fetch } = {}): ApiClient {
  const baseUrl = (config.baseUrl ?? "").replace(/\/+$/, "");
  const fetchImpl = config.fetchImpl ?? ((...args: Parameters<typeof fetch>) => fetch(...args));

  function buildUrl(path: string, query: QueryParams = {}): string {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value === null || value === undefined || value === "") continue;
      params.append(key, String(value));
    }
    const search = params.toString();
    return `${baseUrl}${path}${search ? `?${search}` : ""}`;
  }

  async function get<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const url = buildUrl(path, options.query);
    const controller = new AbortController();
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, options.timeoutMs ?? DEFAULT_TIMEOUT_MS);
    const forwardAbort = () => controller.abort();
    options.signal?.addEventListener("abort", forwardAbort, { once: true });

    try {
      let response: Response;
      try {
        response = await fetchImpl(url, { headers: { Accept: "application/json" }, signal: controller.signal });
      } catch (error) {
        if (options.signal?.aborted) throw new DOMException("Requête annulée", "AbortError");
        if (timedOut) throw new ApiError("timeout", "Le serveur n'a pas répondu à temps.");
        throw new ApiError("network", "Le serveur de l'API est injoignable.", {
          details: { cause: error instanceof Error ? error.message : String(error) },
        });
      }

      let body: unknown;
      try {
        body = await response.json();
      } catch {
        throw new ApiError("invalid_response", "La réponse du serveur n'est pas un JSON valide.", {
          status: response.status,
        });
      }

      if (!response.ok) {
        if (isErrorBody(body)) {
          throw new ApiError("http", body.error.message, {
            status: response.status,
            code: body.error.code,
            details: body.error.details ?? {},
          });
        }
        throw new ApiError("http", `Erreur HTTP ${response.status}.`, {
          status: response.status,
          code: "http_error",
        });
      }

      return body as T;
    } finally {
      clearTimeout(timer);
      options.signal?.removeEventListener("abort", forwardAbort);
    }
  }

  return { buildUrl, get };
}

/** Client par défaut : même origine (relais Vite en développement) sauf configuration contraire. */
export const apiClient = createApiClient({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "" });
