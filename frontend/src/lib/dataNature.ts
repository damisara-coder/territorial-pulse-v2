/**
 * Résumé de la nature des données affichées, à partir du bloc `meta` de l'API.
 *
 * Trois origines strictement distinguées :
 * - fixtures de développement (Personne 3)  → nature `dev_fixture`
 * - données fictives de l'équipe (data/mock) → nature `mock`
 * - données réelles (Personne 1 / Personne 2) → nature `real`, seulement si `is_mock: false`
 *
 * Règle de sécurité : on n'affiche « Données réelles » que si LES DEUX sources
 * disponibles sont réelles. Tout le reste est signalé.
 */

import type { DataNature, SourceStatus } from "../types/contracts";

export type DataNatureLevel = "real" | "fictive" | "mixed" | "undeclared" | "unavailable";

export interface DataNatureSummary {
  level: DataNatureLevel;
  /** Libellé court du badge. */
  label: string;
  /** Phrase d'explication (infobulle, page Méthodologie). */
  description: string;
  /** Afficher le bandeau hachuré en haut de l'écran. */
  showWarningStrip: boolean;
  territorial: string;
  analytics: string;
}

const NATURE_LABELS: Record<DataNature, string> = {
  dev_fixture: "fictives (jeu de développement)",
  mock: "fictives",
  real: "réelles",
  undeclared: "de nature non déclarée",
};

export function describeSource(status: SourceStatus): string {
  if (!status.available || status.nature === null) return "indisponibles";
  return NATURE_LABELS[status.nature];
}

const isFictive = (status: SourceStatus) =>
  status.available && (status.nature === "dev_fixture" || status.nature === "mock");
const isReal = (status: SourceStatus) => status.available && status.nature === "real";
const isUndeclared = (status: SourceStatus) => status.available && status.nature === "undeclared";

export function summarizeDataNature(territorial: SourceStatus, analytics: SourceStatus): DataNatureSummary {
  const parts = { territorial: describeSource(territorial), analytics: describeSource(analytics) };
  const detail = `Indicateurs ${parts.territorial}, analyses ${parts.analytics}.`;

  if (!territorial.available) {
    return {
      level: "unavailable",
      label: "Données indisponibles",
      description: `Le serveur ne fournit pas de données territoriales. ${detail}`,
      showWarningStrip: false,
      ...parts,
    };
  }

  if (isFictive(territorial) || isFictive(analytics)) {
    const devOnly = territorial.nature === "dev_fixture" && (!analytics.available || analytics.nature === "dev_fixture");
    if (isReal(territorial)) {
      return {
        level: "mixed",
        label: "Analyses fictives",
        description: `Les indicateurs sont réels mais les scores et recommandations sont fictifs : ils ne doivent pas être présentés comme des résultats. ${detail}`,
        showWarningStrip: true,
        ...parts,
      };
    }
    return {
      level: "fictive",
      label: devOnly ? "Données fictives — développement" : "Données fictives",
      description: `Aucune valeur affichée ne décrit la réalité. Ne pas publier ni présenter comme un résultat. ${detail}`,
      showWarningStrip: true,
      ...parts,
    };
  }

  if (isUndeclared(territorial) || isUndeclared(analytics)) {
    return {
      level: "undeclared",
      label: "Nature non déclarée",
      description: `Un fichier de données ne déclare pas s'il est fictif. Il est traité comme non vérifié. ${detail}`,
      showWarningStrip: true,
      ...parts,
    };
  }

  return {
    level: "real",
    label: analytics.available ? "Données réelles" : "Données réelles, analyses indisponibles",
    description: detail,
    showWarningStrip: false,
    ...parts,
  };
}
