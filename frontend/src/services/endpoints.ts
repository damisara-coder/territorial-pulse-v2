/**
 * Les 9 endpoints de l'API, décrits comme des « requêtes » typées.
 *
 * Chaque fonction renvoie un ApiQuery : une clé stable (l'URL complète, utilisée
 * pour le cache) et une fonction d'exécution. Les composants n'appellent jamais
 * fetch directement : ils passent un ApiQuery au hook useApiQuery.
 *
 * Contrat : backend/docs/api_endpoints.md.
 */

import type {
  AnalyticsSummaryResponse,
  CompareResponse,
  DashboardResponse,
  GeoResponse,
  HealthResponse,
  IndicatorsResponse,
  RankingResponse,
  RecommendationsListResponse,
  RecommendationsResponse,
  RegionsResponse,
  TerritoriesResponse,
} from "../types/contracts";
import { apiClient, type ApiClient, type QueryParams } from "./apiClient";

export interface ApiQuery<T> {
  /** Clé de cache : l'URL complète de la requête. */
  key: string;
  run: (signal?: AbortSignal) => Promise<T>;
}

export function createEndpoints(client: ApiClient) {
  function query<T>(path: string, params: QueryParams = {}): ApiQuery<T> {
    return {
      key: client.buildUrl(path, params),
      run: (signal) => client.get<T>(path, { query: params, signal }),
    };
  }

  const segment = (value: string) => encodeURIComponent(value);

  return {
    /** GET /api/health — état et nature des sources de données. */
    health: () => query<HealthResponse>("/api/health"),

    /** GET /api/regions */
    regions: () => query<RegionsResponse>("/api/regions"),

    /** GET /api/territories?region=&year= */
    territories: (params: { region?: string; year?: number } = {}) =>
      query<TerritoriesResponse>("/api/territories", params),

    /** GET /api/dashboard/{territory_id}?year= */
    dashboard: (territoryId: string, params: { year?: number } = {}) =>
      query<DashboardResponse>(`/api/dashboard/${segment(territoryId)}`, params),

    /** GET /api/indicators/{territory_id} */
    indicators: (territoryId: string) => query<IndicatorsResponse>(`/api/indicators/${segment(territoryId)}`),

    /** GET /api/ranking?region=&year=&limit= */
    ranking: (params: { region?: string; year?: number; limit?: number } = {}) =>
      query<RankingResponse>("/api/ranking", params),

    /** GET /api/compare?ids=a,b&year= — 2 à 5 territoires. */
    compare: (territoryIds: readonly string[], params: { year?: number } = {}) =>
      query<CompareResponse>("/api/compare", { ids: territoryIds.join(","), ...params }),

    /** GET /api/recommendations/{territory_id} */
    recommendations: (territoryId: string) =>
      query<RecommendationsResponse>(`/api/recommendations/${segment(territoryId)}`),

    /** GET /api/recommendations?region=&priority= */
    recommendationsList: (params: { region?: string; priority?: string } = {}) =>
      query<RecommendationsListResponse>("/api/recommendations", params),

    /** GET /api/analytics/summary — méthodologie et synthèse du moteur de la Personne 2. */
    analyticsSummary: () => query<AnalyticsSummaryResponse>("/api/analytics/summary"),

    /** GET /api/geo/territories — limites des territoires (Personne 1), si produites. */
    geoTerritories: () => query<GeoResponse>("/api/geo/territories"),

    /**
     * Panel complet : GET /api/dashboard/{id} pour chaque territoire, en parallèle.
     * Composition côté client des endpoints existants (aucun nouvel endpoint), mise en
     * cache comme une seule requête.
     */
    panel: (territoryIds: readonly string[]): ApiQuery<DashboardResponse[]> => ({
      key: `panel:${territoryIds.join(",")}`,
      run: (signal) =>
        Promise.all(
          territoryIds.map((id) => client.get<DashboardResponse>(`/api/dashboard/${segment(id)}`, { signal })),
        ),
    }),
  };
}

export type Endpoints = ReturnType<typeof createEndpoints>;

export const endpoints = createEndpoints(apiClient);

/** Bornes de la comparaison, identiques à celles de l'API (422 sinon). */
export const COMPARE_MIN = 2;
export const COMPARE_MAX = 5;
