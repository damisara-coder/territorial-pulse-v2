/**
 * Types des réponses de l'API Territorial Pulse.
 *
 * Miroir exact des schémas Pydantic de backend/api/schemas/ (contrat API PROVISOIRE,
 * voir backend/docs/api_endpoints.md). Les noms de champs restent en snake_case,
 * comme dans les contrats de données : aucun renommage côté frontend.
 *
 * Le frontend n'effectue aucun calcul de score : il affiche ce que l'API renvoie.
 */

// ---------------------------------------------------------------- contrat A (Personne 1)

/** Valeurs des indicateurs. `null` = donnée indisponible, jamais estimée. */
export type IndicatorValues = Record<string, number | null>;

/** Provenance de chaque indicateur (source_id). `null` si la valeur est manquante. */
export type IndicatorSources = Record<string, string | null>;

/**
 * Année réelle de chaque valeur (contrat de données v0.3.0). Peut différer de l'année de
 * référence `year` : elle doit alors être affichée. Clé absente ou objet vide = millésime inconnu.
 */
export type IndicatorYears = Record<string, number | null>;

export interface TerritorialRecord {
  territory_id: string;
  region: string;
  territory_name: string;
  /** Code administratif officiel, `null` tant qu'il n'existe pas (contrat §1.1). */
  admin_code: string | null;
  /** Année de référence du millésime, pas forcément l'année de chaque valeur. */
  year: number;
  indicators: IndicatorValues;
  sources: IndicatorSources;
  indicator_years: IndicatorYears;
  /** Champs ajoutés plus tard par la Personne 1, transmis tels quels. */
  [extra: string]: unknown;
}

// ---------------------------------------------------------------- contrat B (Personne 2)

export interface Trend {
  /** Valeurs à confirmer avec la Personne 2 (le plan ne montre que « improving »). */
  direction: string | null;
  variation: number | null;
  [extra: string]: unknown;
}

export interface Recommendation {
  title: string;
  /** Valeurs à confirmer avec la Personne 2 (le plan ne montre que « high »). */
  priority: string | null;
  reason: string | null;
  actions: string[];
  /** Champs proposés et NON validés (signal, evidence) : présents seulement si la Personne 2 les ajoute. */
  [extra: string]: unknown;
}

export interface AnalyticsResult {
  territory_id: string;
  /** Score relatif au panel de territoires, 0–100. */
  pulse_score: number | null;
  scores: Record<string, number | null>;
  trend: Trend | null;
  recommendations: Recommendation[];
  [extra: string]: unknown;
}

// ---------------------------------------------------------------- meta

/**
 * - dev_fixture : fixture fictive de la Personne 3 (backend/fixtures/)
 * - mock        : données fictives de l'équipe (data/mock/) ou is_mock: true
 * - real        : is_mock: false déclaré par le producteur
 * - undeclared  : is_mock absent → jamais présenté comme réel
 */
export type DataNature = "dev_fixture" | "mock" | "real" | "undeclared";

export interface SourceStatus {
  available: boolean;
  nature: DataNature | null;
  is_mock: boolean | null;
  warning: string | null;
  generated_at: string | null;
  file: string;
  error: string | null;
}

export interface Meta {
  territorial_data: SourceStatus;
  analytics: SourceStatus;
  period: string | null;
  /** Nombre de territoires du panel : le Pulse Score est relatif à ce panel. */
  panel_size: number;
}

// ---------------------------------------------------------------- objets partagés

export interface TerritoryRef {
  territory_id: string;
  region: string;
  territory_name: string;
  admin_code: string | null;
  year: number | null;
}

export type RankMethod = "pulse_score_order";

export interface RankInfo {
  position: number;
  total: number;
  method: RankMethod;
}

// ---------------------------------------------------------------- réponses

export interface HealthResponse {
  status: "ok" | "degraded";
  territorial_data: SourceStatus;
  analytics: SourceStatus;
  issues: string[];
}

export interface RegionItem {
  region: string;
  territory_count: number;
}

export interface RegionsResponse {
  items: RegionItem[];
  meta: Meta;
}

export interface TerritorySummary {
  territory_id: string;
  region: string;
  territory_name: string;
  years_available: number[];
  latest_year: number;
}

export interface TerritoriesResponse {
  items: TerritorySummary[];
  meta: Meta;
}

export interface DashboardResponse {
  territory: TerritoryRef;
  indicators: IndicatorValues;
  sources: IndicatorSources;
  indicator_years: IndicatorYears;
  analytics: AnalyticsResult | null;
  rank: RankInfo | null;
  meta: Meta;
}

export interface IndicatorsResponse {
  territory: TerritoryRef;
  /** Enregistrements du contrat A, par année croissante. */
  history: TerritorialRecord[];
  meta: Meta;
}

export interface RankingItem {
  position: number;
  territory_id: string;
  territory_name: string;
  region: string;
  pulse_score: number;
  trend: Trend | null;
}

export interface RankingResponse {
  year: number | null;
  total: number;
  method: RankMethod;
  items: RankingItem[];
  /** Territoires sans pulse_score : jamais classés derniers. */
  unranked: TerritoryRef[];
  meta: Meta;
}

export interface CompareItem {
  territory: TerritoryRef;
  indicators: IndicatorValues;
  sources: IndicatorSources;
  indicator_years: IndicatorYears;
  analytics: AnalyticsResult | null;
}

export interface CompareResponse {
  year: number | null;
  territories: CompareItem[];
  meta: Meta;
}

export interface TerritoryRecommendations {
  territory: TerritoryRef;
  pulse_score: number | null;
  recommendations: Recommendation[];
}

export interface RecommendationsResponse extends TerritoryRecommendations {
  meta: Meta;
}

export interface RecommendationsListResponse {
  items: TerritoryRecommendations[];
  meta: Meta;
}

// ---------------------------------------------------------------- erreurs

export type ApiErrorCode =
  | "territory_not_found"
  | "year_not_available"
  | "validation_error"
  | "data_source_unavailable"
  | "invalid_data_file"
  | "not_found"
  | "http_error"
  | "internal_error";

export interface ApiErrorBody {
  error: {
    code: ApiErrorCode | string;
    message: string;
    details: Record<string, unknown>;
  };
}
