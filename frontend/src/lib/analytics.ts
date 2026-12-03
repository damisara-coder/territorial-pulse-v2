/**
 * Présentation des résultats du moteur d'analyse (Personne 2).
 * Aucune de ces fonctions ne calcule de score : elles mettent en forme ce que le moteur fournit.
 */

import { formatNumber } from "./format";
import { getIndicator, getScoreDimension } from "./indicatorCatalog";
import type { RecommendationEvidence } from "../types/contracts";

/** Couverture 0–1 → « 55 % ». */
export function formatCoverage(coverage: number | null | undefined): string | null {
  if (coverage === null || coverage === undefined || !Number.isFinite(coverage)) return null;
  return `${formatNumber(coverage * 100, 0)} %`;
}

/** Avertissement à afficher quand le score repose sur une partie seulement de l'indice. */
export function reliabilityNotice(result: { reliable: boolean | null; coverage: number | null } | null | undefined): string | null {
  if (!result || result.reliable !== false) return null;
  const coverage = formatCoverage(result.coverage);
  return coverage
    ? `Indice partiel : ${coverage} du poids repose sur des données mesurées.`
    : "Indice partiel : couverture des données insuffisante.";
}

/** Intervalle de rang [min, max] → texte. */
export function formatRankInterval(interval: number[] | null | undefined): string | null {
  if (!interval || interval.length !== 2) return null;
  const [low, high] = interval as [number, number];
  return low === high ? "rang stable quels que soient les poids" : `rang possible : ${low} à ${high}`;
}

const EVIDENCE_LABELS: Record<string, string> = {
  pulse_score: "Pulse Score",
  tpi_change_3m: "Évolution du Pulse Score sur 3 mois",
  tpi_change_12m: "Évolution du Pulse Score sur 12 mois",
  business_change_12m: "Évolution du dynamisme entrepreneurial sur 12 mois",
  stress_worst_loss: "Perte maximale au crash-test",
  stress_worst_label: "Scénario le plus défavorable",
  stress_main_exposure: "Exposition principale",
  n_alerts_negative: "Alertes négatives",
  tourism_potential: "Potentiel touristique identifié",
};

function evidenceLabel(key: string): string {
  if (EVIDENCE_LABELS[key]) return EVIDENCE_LABELS[key];
  const indicator = getIndicator(key);
  if (!indicator.isUnknown) return indicator.label;
  const dimension = getScoreDimension(key);
  return dimension.provisional ? key : dimension.label;
}

function evidenceValue(value: unknown): string {
  if (value === null || value === undefined) return "non disponible";
  if (typeof value === "boolean") return value ? "oui" : "non";
  if (typeof value === "number") return formatNumber(value, Number.isInteger(value) ? 0 : 1) ?? "non disponible";
  if (Array.isArray(value)) return value.map(evidenceValue).join(", ");
  return String(value);
}

export interface EvidenceItem {
  label: string;
  value: string;
}

/** Preuves d'une recommandation : objet { clé: valeur } du moteur, ou liste de clés. */
export function describeEvidence(evidence: RecommendationEvidence | null | undefined): EvidenceItem[] {
  if (!evidence) return [];
  if (Array.isArray(evidence)) {
    return evidence.filter((key): key is string => typeof key === "string").map((key) => ({ label: evidenceLabel(key), value: "" }));
  }
  return Object.entries(evidence).map(([key, value]) => ({ label: evidenceLabel(key), value: evidenceValue(value) }));
}

export interface ComponentRow {
  key: string;
  label: string;
  /** Score 0–100 de la composante, ou null si non mesurée. */
  score: number | null;
  /** Poids dans l'indice (0–1), s'il est connu. */
  weight: number | null;
}

/** Composantes du score, dans l'ordre décroissant des poids du moteur (sinon ordre reçu). */
export function componentRows(
  scores: Record<string, number | null>,
  weights: Record<string, number> | null | undefined,
): ComponentRow[] {
  const keys = [...new Set([...Object.keys(weights ?? {}), ...Object.keys(scores)])];
  const rows = keys.map((key) => ({
    key,
    label: getScoreDimension(key).label,
    score: scores[key] ?? null,
    weight: weights?.[key] ?? null,
  }));
  return weights ? rows.sort((a, b) => (b.weight ?? -1) - (a.weight ?? -1)) : rows;
}

const CAPABILITY_LABELS: Record<string, string> = {
  time_series: "Séries temporelles",
  trends: "Tendances",
  alerts: "Alertes",
  nowcast: "Estimation en temps réel du chômage (nowcast)",
  lead_lag: "Indicateurs avancés",
  policy_evaluation: "Évaluation de politique publique",
  ranking: "Classement",
  territory_sheet: "Fiche territoire",
  recommendations: "Recommandations",
  typology: "Typologie",
  weights_robustness: "Robustesse aux poids",
  simulator: "Simulateur",
  crash_test: "Crash-test",
  budget_optimizer: "Optimisation budgétaire",
};

/** Analyses que le moteur ne peut pas produire avec les données disponibles. */
export function unavailableCapabilities(capabilities: Record<string, boolean> | null | undefined): string[] {
  return Object.entries(capabilities ?? {})
    .filter(([, available]) => !available)
    .map(([key]) => CAPABILITY_LABELS[key] ?? key);
}
