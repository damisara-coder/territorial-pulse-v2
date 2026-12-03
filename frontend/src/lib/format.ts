/**
 * Formatage des valeurs pour l'affichage (locale française).
 *
 * Règle : une valeur `null` n'est JAMAIS formatée comme 0. Les fonctions
 * renvoient `null` et c'est le composant MissingValue qui affiche « Non mesuré ».
 */

const LOCALE = "fr-FR";
const NBSP = " ";
const MINUS = "−";

export function formatNumber(value: number | null | undefined, fractionDigits = 0): string | null {
  if (value === null || value === undefined || !Number.isFinite(value)) return null;
  return new Intl.NumberFormat(LOCALE, {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(value);
}

/** Valeur déjà exprimée en pourcentage (ex. 15.3 → « 15,3 % »). */
export function formatPercent(value: number | null | undefined, fractionDigits = 1): string | null {
  const formatted = formatNumber(value, fractionDigits);
  return formatted === null ? null : `${formatted}${NBSP}%`;
}

/** Variation signée avec un vrai signe moins (ex. « +3,5 », « −1,9 »). */
export function formatSigned(value: number | null | undefined, fractionDigits = 1): string | null {
  if (value === null || value === undefined || !Number.isFinite(value)) return null;
  const abs = formatNumber(Math.abs(value), fractionDigits);
  if (value > 0) return `+${abs}`;
  if (value < 0) return `${MINUS}${abs}`;
  return abs;
}

/** Score 0–100 sans décimale inutile (72 → « 72 », 72.5 → « 72,5 »). */
export function formatScore(value: number | null | undefined): string | null {
  if (value === null || value === undefined || !Number.isFinite(value)) return null;
  return formatNumber(value, Number.isInteger(value) ? 0 : 1);
}

/** Date ISO → « 2 déc. 2026 ». Renvoie null si la date est absente ou illisible. */
export function formatDate(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return null;
  return new Intl.DateTimeFormat(LOCALE, { day: "numeric", month: "short", year: "numeric" }).format(date);
}

/** Rang ordinal français : 1 → « 1er », 2 → « 2e ». */
export function formatRank(position: number): string {
  return position === 1 ? "1er" : `${position}e`;
}
