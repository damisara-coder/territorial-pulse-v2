/** Préférence système « réduire les animations » (les transitions CSS sont déjà neutralisées dans index.css). */
export function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches === true;
}

/** Durée d'une animation pilotée en JavaScript : 0 si l'utilisateur a demandé moins d'animations. */
export function motionDuration(ms: number): number {
  return prefersReducedMotion() ? 0 : ms;
}
