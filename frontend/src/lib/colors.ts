/**
 * Couleurs des graphiques, toutes issues des tokens validés de index.css.
 * Séquentielle teal = intensité d'un score ; violet = exposition aux chocs ; bleu nuit = radiance
 * nocturne (indicateur brut) ;
 * catégorielle = au plus 3 territoires comparés (limite validée pour la lisibilité).
 */

export const SEQ_STEPS = 5;
const SEQ = ["--color-seq-1", "--color-seq-2", "--color-seq-3", "--color-seq-4", "--color-seq-5"] as const;
const EXP = ["--color-exp-1", "--color-exp-2", "--color-exp-3", "--color-exp-4", "--color-exp-5"] as const;
const LOSS = ["--color-loss-1", "--color-loss-2", "--color-loss-3", "--color-loss-4", "--color-loss-5"] as const;
const NIGHT = ["--color-night-1", "--color-night-2", "--color-night-3", "--color-night-4", "--color-night-5"] as const;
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

/** Perte (crash-test) : corail, plus clair = perte plus forte (même convention que les autres rampes). */
export function lossColor(step: number): string {
  return `var(${LOSS[Math.max(0, Math.min(SEQ_STEPS - 1, step))]})`;
}

/** Radiance nocturne (VIIRS) : bleu nuit, plus clair = plus lumineux. */
export function nightColor(step: number): string {
  return `var(${NIGHT[Math.max(0, Math.min(SEQ_STEPS - 1, step))]})`;
}

export type Ramp = "seq" | "exp" | "loss" | "night";

export function rampColor(ramp: Ramp, step: number): string {
  if (ramp === "seq") return seqColor(step);
  if (ramp === "exp") return expColor(step);
  if (ramp === "night") return nightColor(step);
  return lossColor(step);
}

/**
 * Variation signée (perte ou gain de points) → fond et texte d'une case.
 * Teal pour un gain, corail pour une perte, intensité proportionnelle à |valeur| / maxAbs ;
 * 0 exact = fond neutre (pas de choc ressenti). null n'est jamais passé ici (non mesuré ≠ 0).
 */
export function divergingFill(value: number, maxAbs: number): { background: string; color: string; step: number | null } {
  if (value === 0 || maxAbs <= 0) return { background: "var(--color-surface-3)", color: "var(--color-ink-2)", step: null };
  const step = stepOf(Math.abs(value), [0, maxAbs]);
  return value > 0
    ? { background: seqColor(step), color: textOnStep(step, "seq"), step }
    : { background: lossColor(step), color: textOnStep(step, "loss"), step };
}

/** Couleur du texte posé sur une case colorée : claire sur les 2 teintes foncées, sombre sinon (contrastes vérifiés). */
export function textOnStep(step: number, ramp: Ramp = "seq"): string {
  if (ramp === "loss" || ramp === "night") return step <= 0 ? "var(--color-on-strong)" : "var(--color-on-bright)";
  if (ramp === "exp") return step <= 1 ? "var(--color-on-strong)" : "var(--color-on-bright)";
  return step <= 1 ? "var(--color-on-strong)" : "var(--color-on-bright)";
}

/** Bornes affichées d'une classe, pour les légendes : « 40 – 60 ». */
export function stepBounds(step: number, domain: readonly [number, number]): [number, number] {
  const [min, max] = domain;
  const size = (max - min) / SEQ_STEPS;
  return [min + step * size, min + (step + 1) * size];
}

/**
 * Classe (0–4) sur une échelle logarithmique : pour une grandeur strictement positive très
 * asymétrique (radiance nocturne : facteur 30 entre extrêmes), où des classes linéaires
 * mettraient presque tous les territoires dans la première. Domaine et valeur doivent être > 0.
 */
export function logStepOf(value: number, domain: readonly [number, number]): number {
  const [min, max] = domain;
  if (value <= 0 || min <= 0) return 0;
  return stepOf(Math.log(value), [Math.log(min), Math.log(max)]);
}

/** Bornes d'une classe logarithmique (inverse de logStepOf). */
export function logStepBounds(step: number, domain: readonly [number, number]): [number, number] {
  const [a, b] = stepBounds(step, [Math.log(domain[0]), Math.log(domain[1])]);
  return [Math.exp(a), Math.exp(b)];
}
