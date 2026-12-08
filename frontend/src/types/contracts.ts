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

// ---------------------------------------------------------------- contrat B (moteur de la Personne 2)

export interface Trend {
  /** improving | stable | declining ; une autre valeur est transmise telle quelle. */
  direction: string | null;
  /** `null` = non calculable (ex. une seule période de données). */
  variation: number | null;
  variation_12m: number | null;
  /** Fenêtre de `variation`, ex. « 3 mois ». */
  window: string | null;
  [extra: string]: unknown;
}

/** Valeurs qui justifient une recommandation, telles que calculées par le moteur. */
export type RecommendationEvidence = Record<string, unknown> | unknown[];

export interface Recommendation {
  title: string;
  /** high | medium | low ; une autre valeur est transmise telle quelle. */
  priority: string | null;
  reason: string | null;
  actions: string[];
  /** Identifiant de la règle déclenchée. */
  id: string | null;
  /** Règle explicite, ex. « SI TPI > 65 ET stable ou en hausse sur 12 mois ». */
  rule: string | null;
  evidence: RecommendationEvidence | null;
  disclaimer: string | null;
  [extra: string]: unknown;
}

export interface AnalyticsResult {
  territory_id: string;
  /** Score relatif au panel de territoires, 0–100. */
  pulse_score: number | null;
  scores: Record<string, number | null>;
  trend: Trend | null;
  recommendations: Recommendation[];
  /** Période des résultats, ex. « 2024-01 ». */
  period: string | null;
  /** Part du poids de l'indice reposant sur des données mesurées (0–1). */
  coverage: number | null;
  /** Couverture suffisante selon le seuil du moteur. */
  reliable: boolean | null;
  rank: number | null;
  /** Rangs possibles selon la sensibilité aux poids, [min, max]. */
  rank_interval: number[] | null;
  typology: string | null;
  /** Synthèse rédigée par le moteur. */
  narrative: string | null;
  /** Autres champs du moteur (exposition, priorité d'investissement…), transmis tels quels. */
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

/** analytics_rank = rang du moteur ; pulse_score_order = à défaut, tri du score fourni. */
export type RankMethod = "analytics_rank" | "pulse_score_order";

export interface RankInfo {
  position: number;
  total: number;
  method: RankMethod;
  rank_interval: number[] | null;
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
  rank_interval: number[] | null;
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

// ---------------------------------------------------------------- résumé du moteur (GET /api/analytics/summary)
// Structures définies par le moteur de la Personne 2 et transmises telles quelles.
// Seuls les champs affichés sont typés ; les autres restent accessibles en `unknown`.

export interface EngineDataQuality {
  completeness_rate: number | null;
  checks_passed: number | null;
  checks_total: number | null;
  dataset_version: string | null;
  missing: Array<{ territory_name: string | null; indicator: string | null; reason: string | null }>;
  warnings: string[];
  [extra: string]: unknown;
}

export interface EngineMeta {
  generated_at: string | null;
  latest_period: string | null;
  data_mode: string | null;
  n_periods: number | null;
  is_synthetic: boolean | null;
  warning: string | null;
  /** Avis sur l'indice partiel, ex. « TPI partiel : 55 % du poids… ». */
  index_notice: string | null;
  /** Analyses possibles avec les données disponibles. */
  capabilities: Record<string, boolean>;
  /** Indicateurs écartés de l'indice et pourquoi. */
  excluded_indicators: Record<string, string>;
  missing_indicators: string[];
  nowcast_unavailable_reason: string | null;
  data_quality: EngineDataQuality | null;
  data_warnings: string[];
  [extra: string]: unknown;
}

export interface EngineIndicator {
  key: string;
  label: string;
  component: string;
  direction: string;
  source: string;
  kind: string;
  interpretation: string;
  limits: string;
  [extra: string]: unknown;
}

export interface EngineMethodology {
  formula: string;
  weights: Record<string, number>;
  normalisation: string;
  missing_values: string;
  indicators: EngineIndicator[];
  [extra: string]: unknown;
}

export interface RegionSummary {
  regional_tpi: number | null;
  regional_tpi_change_12m: number | null;
  top: string | null;
  bottom: string | null;
  spread_top_bottom: number | null;
  n_alerts: number | null;
  [extra: string]: unknown;
}

/** Conséquence d'un scénario pour un territoire (stress_test.scenarios[k].territories[]). */
export interface StressScenarioRow {
  territory_id: string;
  territory_name: string;
  /** Pulse Score avant et après le choc, recalculés par le moteur. */
  tpi_before: number;
  tpi_after: number;
  /** Variation en points (négative = perte, positive = gain). */
  delta: number;
  /** Canal de plus forte contribution (exposition × |choc|), ou null. */
  main_channel: string | null;
  /** Variation relative de chaque indicateur touché, en % (ex. -30 = -30 %). */
  indicator_changes: Record<string, number>;
  /** L'exposition du territoire est renseignée dans le moteur. */
  exposure_known: boolean;
  /** Rangs avant / après, tous les territoires subissant le même scénario. */
  rank_before: number;
  rank_after: number;
  [extra: string]: unknown;
}

export interface StressScenario {
  label: string;
  story: string;
  /** Scénario favorable (gains) : ne compte pas dans les pertes ni la résilience. */
  positive: boolean;
  /** Choc par canal, relatif (ex. -0.25 = -25 %). */
  shocks: Record<string, number>;
  territories: StressScenarioRow[];
  [extra: string]: unknown;
}

/** Synthèse par territoire, sur les seuls scénarios défavorables (stress_test.territories[id]). */
export interface StressTerritory {
  territory_name: string;
  mean_loss: number;
  worst_scenario: string;
  worst_scenario_label: string;
  worst_loss: number;
  main_exposure: string | null;
  main_exposure_label: string | null;
  losses: Record<string, number>;
  /** 0–100, relative au panel : 100 = plus petite perte moyenne, 0 = plus grande. */
  resilience: number;
  profile: string;
  [extra: string]: unknown;
}

export interface StressChannel {
  label: string;
  detail: string;
  calibrate_with: string;
  [extra: string]: unknown;
}

export interface StressCalibration {
  /** « mesuré », « mesuré (proxy) » ou « hypothèse ». */
  status: string;
  source: string | null;
  note: string;
  [extra: string]: unknown;
}

export interface StressTest {
  method: string;
  headline: string | null;
  measured_finding: string | null;
  scenarios: Record<string, StressScenario>;
  channels: Record<string, StressChannel>;
  calibration: Record<string, StressCalibration>;
  /** Exposition de chaque territoire (par nom) à chaque canal, 0 à 1. */
  exposure: Record<string, Record<string, number>>;
  /** Variation relative d'un indicateur par unité d'exposition × choc, par canal. */
  elasticities: Record<string, Record<string, number>>;
  territories: Record<string, StressTerritory>;
  [extra: string]: unknown;
}

export interface AnalyticsSummaryResponse {
  /** false si les résultats ne viennent pas du moteur (fixture de développement). */
  available: boolean;
  engine_meta: EngineMeta | null;
  methodology: EngineMethodology | null;
  region_summary: RegionSummary | null;
  typology: Record<string, unknown> | null;
  stress_test: StressTest | null;
  meta: Meta;
}

// ---------------------------------------------------------------- géographie (GET /api/geo/territories)

/** Bloc de provenance du GeoJSON de la Personne 1 (licence, millésime, avertissement). */
export interface GeoSource {
  source_id?: string;
  licence?: string;
  millesime?: string;
  source_amont?: string;
  source_amont_url?: string;
  /** Mention à afficher avec la carte (ex. « © contributeurs OpenStreetMap »). */
  attribution?: string;
  avertissement?: string;
  date_telechargement?: string;
  [extra: string]: unknown;
}

/** Province voisine hors périmètre : repère visuel, sans données. */
export interface ContextFeature {
  type: "Feature";
  properties: { iso_3166_2?: string; source_name?: string; [extra: string]: unknown };
  geometry: { type: "Polygon" | "MultiPolygon"; coordinates: unknown };
}

export interface TerritoryFeature {
  type: "Feature";
  properties: { territory_id: string; territory_name?: string; shapeName?: string; [extra: string]: unknown };
  geometry: { type: "Polygon" | "MultiPolygon"; coordinates: unknown };
}

export interface GeoResponse {
  /** false seulement si aucun fichier de limites n'est lisible sur le serveur. */
  available: boolean;
  file: string | null;
  /** pipeline : extraction geoBoundaries de la Personne 1 ; reference : limites versionnées (OpenStreetMap). */
  origin: "pipeline" | "reference" | null;
  source: GeoSource | null;
  geojson: { type: "FeatureCollection"; features: TerritoryFeature[] } | null;
  context: { type: "FeatureCollection"; features: ContextFeature[] } | null;
  unmatched_territory_ids: string[];
  reason: string | null;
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
