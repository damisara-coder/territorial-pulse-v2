/**
 * Mode présentation : interface épurée et parcours guidé pour le jury.
 *
 * Les étapes sont construites à partir des données réelles (classement, synthèse du moteur,
 * recommandations de priorité haute) par lib/insights.ts. Chaque étape ouvre une page de
 * l'application ; on navigue avec ← → (ou Page précédente / suivante, Espace) et on quitte
 * avec Échap.
 */

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useNavigate } from "react-router";

import { useApiQuery } from "../hooks/useApiQuery";
import { buildPresentationSteps, type PresentationStep } from "../lib/insights";
import { prefersReducedMotion } from "../lib/motion";
import { endpoints } from "../services/endpoints";

export interface PresentationState {
  active: boolean;
  steps: PresentationStep[];
  index: number;
  start: () => void;
  stop: () => void;
  go: (index: number) => void;
}

const PresentationContext = createContext<PresentationState | null>(null);

/** Vrai si l'événement vient d'un champ de saisie : les raccourcis clavier l'ignorent. */
export function isTypingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return target.isContentEditable || ["INPUT", "SELECT", "TEXTAREA"].includes(target.tagName);
}

/** Amène le sujet de l'étape à l'écran une fois la page affichée (ou le haut de page). */
function revealStep(anchor: string | undefined) {
  const smooth = !prefersReducedMotion();
  let tries = 0;
  const attempt = () => {
    const target = anchor ? document.getElementById(anchor) : null;
    if (target) target.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "start" });
    else if (anchor && tries++ < 20) window.setTimeout(attempt, 100);
    else window.scrollTo({ top: 0, behavior: smooth ? "smooth" : "auto" });
  };
  window.setTimeout(attempt, 60);
}

export function PresentationProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [active, setActive] = useState(false);
  const [index, setIndex] = useState(0);
  const ranking = useApiQuery(endpoints.ranking());
  const summary = useApiQuery(endpoints.analyticsSummary());
  const high = useApiQuery(endpoints.recommendationsList({ priority: "high" }));

  const steps = useMemo(() => {
    const count = high.data ? high.data.items.reduce((n, item) => n + item.recommendations.length, 0) : null;
    return buildPresentationSteps(ranking.data?.items ?? [], summary.data?.available ? summary.data : null, count);
  }, [ranking.data, summary.data, high.data]);

  const go = useCallback(
    (next: number) => {
      const bounded = Math.max(0, Math.min(steps.length - 1, next));
      const step = steps[bounded];
      if (!step) return;
      setIndex(bounded);
      navigate(step.to);
      revealStep(step.anchor);
    },
    [steps, navigate],
  );
  const start = useCallback(() => {
    setActive(true);
    go(0);
  }, [go]);
  const stop = useCallback(() => setActive(false), []);

  useEffect(() => {
    if (!active) return;
    const onKey = (event: KeyboardEvent) => {
      if (isTypingTarget(event.target) || event.altKey || event.ctrlKey || event.metaKey) return;
      if (["ArrowRight", "PageDown", " "].includes(event.key)) {
        event.preventDefault();
        go(index + 1);
      } else if (["ArrowLeft", "PageUp"].includes(event.key)) {
        event.preventDefault();
        go(index - 1);
      } else if (event.key === "Home") {
        go(0);
      } else if (event.key === "Escape" && !document.fullscreenElement) {
        stop();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [active, index, go, stop]);

  const value = useMemo(() => ({ active, steps, index, start, stop, go }), [active, steps, index, start, stop, go]);
  return <PresentationContext.Provider value={value}>{children}</PresentationContext.Provider>;
}

export function usePresentation(): PresentationState {
  const value = useContext(PresentationContext);
  if (!value) throw new Error("usePresentation doit être utilisé dans <PresentationProvider>.");
  return value;
}

/**
 * Raccourcis ← → pour passer d'un territoire à l'autre. Désactivés pendant une présentation
 * (les flèches font alors avancer le parcours) et dans les champs de saisie.
 */
export function useArrowNavigation(enabled: boolean, onPrev: () => void, onNext: () => void) {
  const { active } = usePresentation();
  useEffect(() => {
    if (!enabled || active) return;
    const onKey = (event: KeyboardEvent) => {
      if (isTypingTarget(event.target) || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (event.key === "ArrowLeft") onPrev();
      if (event.key === "ArrowRight") onNext();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [enabled, active, onPrev, onNext]);
}
