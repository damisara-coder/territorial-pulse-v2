/**
 * Millésime des valeurs (contrat de données v0.3.0, `indicator_years`).
 *
 * Règle d'affichage : une valeur plus ancienne que l'année de référence n'est jamais
 * présentée comme récente, et une valeur dont l'année est inconnue ne reçoit pas
 * l'année de référence par défaut.
 */

export type Vintage =
  /** Valeur non mesurée : pas d'année à afficher. */
  | { kind: "missing" }
  /** Valeur de l'année de référence. */
  | { kind: "current"; year: number }
  /** Valeur plus ancienne que l'année de référence : l'année doit être affichée. */
  | { kind: "older"; year: number; referenceYear: number }
  /** Valeur datée après l'année de référence : incohérence à signaler. */
  | { kind: "later"; year: number; referenceYear: number }
  /** Valeur mesurée sans année fournie : millésime inconnu. */
  | { kind: "unknown" };

export function describeVintage(
  value: number | null | undefined,
  indicatorYear: number | null | undefined,
  referenceYear: number | null | undefined,
): Vintage {
  if (value === null || value === undefined) return { kind: "missing" };
  if (indicatorYear === null || indicatorYear === undefined) return { kind: "unknown" };
  if (referenceYear === null || referenceYear === undefined || indicatorYear === referenceYear) {
    return { kind: "current", year: indicatorYear };
  }
  return indicatorYear < referenceYear
    ? { kind: "older", year: indicatorYear, referenceYear }
    : { kind: "later", year: indicatorYear, referenceYear };
}

/** Le millésime doit-il être signalé à côté de la valeur ? */
export function vintageNeedsAttention(vintage: Vintage): boolean {
  return vintage.kind === "older" || vintage.kind === "later" || vintage.kind === "unknown";
}

/** Texte court du millésime, ou null s'il n'y a rien à afficher. */
export function vintageLabel(vintage: Vintage): string | null {
  switch (vintage.kind) {
    case "missing":
      return null;
    case "current":
      return `Année ${vintage.year}`;
    case "older":
      return `Valeur de ${vintage.year}, antérieure à ${vintage.referenceYear}`;
    case "later":
      return `Valeur datée de ${vintage.year}, après ${vintage.referenceYear} : à vérifier`;
    case "unknown":
      return "Année de la valeur non précisée";
  }
}
