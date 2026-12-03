/**
 * Catalogue d'AFFICHAGE des indicateurs et des dimensions de score.
 *
 * Indicateurs : libellés, unités et avertissements repris du contrat de données
 * de la Personne 1 (docs/api_contract.md v0.3.0, sections 2 et 2.1).
 * Dimensions de score : libellés des composantes du moteur de la Personne 2
 * (analytics/core/indicators.py, COMPONENTS).
 *
 * Ce fichier ne contient aucune règle de calcul ni de sens « favorable /
 * défavorable » : ces décisions appartiennent au module Analytics.
 */

import { formatNumber, formatPercent } from "./format";

export type IndicatorKind = "percent" | "count" | "decimal";

export interface IndicatorDefinition {
  key: string;
  label: string;
  /** Libellé court pour les en-têtes de tableau. */
  shortLabel: string;
  kind: IndicatorKind;
  /** Unité affichée après la valeur (vide pour un pourcentage). */
  unit: string;
  /** Source alternative : signal indirect, pas une mesure économique. */
  isAlternative: boolean;
  /** Précaution d'interprétation à afficher avec la valeur. */
  caveat: string | null;
  /** Indicateur absent du catalogue : affiché avec sa clé brute. */
  isUnknown?: boolean;
}

export const INDICATORS: readonly IndicatorDefinition[] = [
  {
    key: "unemployment_rate",
    label: "Taux de chômage (recensement)",
    shortLabel: "Chômage (RGPH)",
    kind: "percent",
    unit: "",
    isAlternative: false,
    caveat:
      "Taux du recensement RGPH 2024, différent du taux de l'Enquête sur la main-d'œuvre (EMO) publié chaque trimestre. Les deux chiffres ne sont pas comparables.",
  },
  {
    key: "population",
    label: "Population municipale",
    shortLabel: "Population",
    kind: "count",
    unit: "habitants",
    isAlternative: false,
    caveat: null,
  },
  {
    key: "establishment_count",
    label: "Établissements à but lucratif",
    shortLabel: "Établissements",
    kind: "count",
    unit: "établissements",
    isAlternative: false,
    caveat: "Établissements marchands uniquement : les services publics sont exclus.",
  },
  {
    key: "tourism_activity",
    label: "Nuitées dans les hébergements classés",
    shortLabel: "Nuitées",
    kind: "count",
    unit: "nuitées",
    isAlternative: false,
    caveat:
      "Hébergements classés uniquement : sous-estime les territoires ruraux. Publié par destination touristique, pas par province.",
  },
  {
    key: "night_lights",
    label: "Radiance nocturne moyenne (VIIRS)",
    shortLabel: "Radiance nocturne",
    kind: "decimal",
    unit: "nW·cm⁻²·sr⁻¹",
    isAlternative: true,
    caveat:
      "Signal satellite indirect, pas une mesure économique. Sensible à l'éclairage public, aux zones portuaires et au passage aux LED. À lire comme une tendance relative.",
  },
];

const BY_KEY = new Map(INDICATORS.map((definition) => [definition.key, definition]));

export function getIndicator(key: string): IndicatorDefinition {
  return (
    BY_KEY.get(key) ?? {
      key,
      label: key,
      shortLabel: key,
      kind: "decimal",
      unit: "",
      isAlternative: false,
      caveat: null,
      isUnknown: true,
    }
  );
}

/** Clés dans l'ordre du catalogue, puis les clés inconnues dans leur ordre d'arrivée. */
export function orderIndicatorKeys(keys: Iterable<string>): string[] {
  const present = new Set(keys);
  const known = INDICATORS.map((d) => d.key).filter((key) => present.has(key));
  const unknown = [...present].filter((key) => !BY_KEY.has(key));
  return [...known, ...unknown];
}

/** Valeur formatée sans unité, ou null si non mesurée. */
export function formatIndicatorValue(key: string, value: number | null | undefined): string | null {
  const { kind } = getIndicator(key);
  if (kind === "percent") return formatPercent(value, 1);
  if (kind === "count") return formatNumber(value, 0);
  return formatNumber(value, 2);
}

// ---------------------------------------------------------------- dimensions de score (Analytics)

export interface ScoreDimension {
  key: string;
  label: string;
  provisional: boolean;
}

const SCORE_DIMENSIONS: Record<string, string> = {
  employment: "Emploi",
  business: "Dynamisme entrepreneurial",
  tourism: "Activité touristique",
  night_lights: "Luminosité nocturne",
  web: "Signaux web",
};

export function getScoreDimension(key: string): ScoreDimension {
  const label = SCORE_DIMENSIONS[key];
  return { key, label: label ?? key, provisional: label === undefined };
}

// ---------------------------------------------------------------- tendance et priorité (Analytics)

export interface TrendPresentation {
  label: string;
  symbol: "↑" | "↓" | "→" | "?" | "–";
  tone: "good" | "critical" | "neutral";
  /** La tendance a-t-elle réellement été calculée ? */
  computed: boolean;
}

/**
 * Tendance fournie par le moteur. Sans variation chiffrée (ex. une seule période de
 * données), la tendance n'est pas calculable : on ne l'affiche jamais comme « stable ».
 */
export function presentTrend(trend: { direction: string | null; variation: number | null } | null | undefined): TrendPresentation {
  if (!trend || trend.variation === null || trend.variation === undefined) {
    return { label: "Tendance non calculable", symbol: "–", tone: "neutral", computed: false };
  }
  const base = presentDirection(trend.direction);
  return { ...base, computed: true };
}

function presentDirection(direction: string | null | undefined): Omit<TrendPresentation, "computed"> {
  switch (direction) {
    case "improving":
      return { label: "En amélioration", symbol: "↑", tone: "good" };
    case "declining":
      return { label: "En recul", symbol: "↓", tone: "critical" };
    case "stable":
      return { label: "Stable", symbol: "→", tone: "neutral" };
    case null:
    case undefined:
      return { label: "Tendance non disponible", symbol: "?", tone: "neutral" };
    default:
      return { label: direction, symbol: "?", tone: "neutral" };
  }
}

export interface PriorityPresentation {
  label: string;
  tone: "critical" | "serious" | "neutral";
  /** Ordre de tri : plus petit = plus prioritaire. */
  order: number;
}

/** Valeurs du moteur de la Personne 2. Une valeur inconnue est affichée telle quelle. */
export function presentPriority(priority: string | null | undefined): PriorityPresentation {
  switch (priority) {
    case "high":
      return { label: "Priorité haute", tone: "critical", order: 0 };
    case "medium":
      return { label: "Priorité moyenne", tone: "serious", order: 1 };
    case "low":
      return { label: "Priorité basse", tone: "neutral", order: 2 };
    case null:
    case undefined:
      return { label: "Priorité non définie", tone: "neutral", order: 3 };
    default:
      return { label: `Priorité : ${priority}`, tone: "neutral", order: 3 };
  }
}
