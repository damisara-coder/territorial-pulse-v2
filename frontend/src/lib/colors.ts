/**
 * Couleurs des graphiques, toutes issues des tokens validés de index.css.
 * Séquentielle teal = intensité d'un score ; violet = exposition aux chocs ;
 * catégorielle = au plus 3 territoires comparés (limite validée pour la lisibilité).
 */

export const SEQ_STEPS = 5;
const SEQ = ["--color-seq-1", "--color-seq-2", "--color-seq-3", "--color-seq-4", "--color-seq-5"] as const;
const EXP = ["--color-exp-1", "--color-exp-2", "--color-exp-3", "--color-exp-4", "--color-exp-5"] as const;
export const CATEGORICAL = ["var(--color-cat-1)", "var(--color-cat-2)", "var(--color-cat-3)"] as const;

/** Classe (0–4) d'une valeur dans un domaine, bornée. */
export function stepOf(value: number, domain: readonly [number, number]): number {
  const [min, max] = domain;
  if (max <= min) return SEQ_STEPS - 1;
  const ratio = (value - min) / (max - min);
  return Math.max(0, Math.min(SEQ_STEPS - 1, Math.floor(ratio * SEQ_STEPS)));
}

export function seqColor(step: number): string {
  return `var(${SEQ[Math.max(0, Math.min(SEQ_STEPS - 1, step))]})`;
}

export function expColor(step: number): string {
  return `var(${EXP[Math.max(0, Math.min(SEQ_STEPS - 1, step))]})`;
}

/** Couleur du texte posé sur une case colorée : claire sur les 2 teintes foncées, sombre sinon (contrastes vérifiés). */
export function textOnStep(step: number, ramp: "seq" | "exp" = "seq"): string {
  if (ramp === "exp") return step <= 1 ? "var(--color-on-strong)" : "var(--color-on-bright)";
  return step <= 1 ? "var(--color-on-strong)" : "var(--color-on-bright)";
}

/** Bornes affichées d'une classe, pour les légendes : « 40 – 60 ». */
export function stepBounds(step: number, domain: readonly [number, number]): [number, number] {
  const [min, max] = domain;
  const size = (max - min) / SEQ_STEPS;
  return [min + step * size, min + (step + 1) * size];
}
