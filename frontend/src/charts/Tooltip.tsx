import { useCallback, useState, type ReactNode } from "react";

export interface TooltipState {
  x: number;
  y: number;
  content: ReactNode;
}

/** Infobulle positionnée dans le conteneur du graphique (souris, toucher et clavier). */
export function useTooltip() {
  const [tip, setTip] = useState<TooltipState | null>(null);
  const show = useCallback((content: ReactNode, x: number, y: number) => setTip({ content, x, y }), []);
  const hide = useCallback(() => setTip(null), []);
  return { tip, show, hide };
}

/** Position relative au conteneur à partir d'un événement souris ou d'un élément focalisé. */
export function relativePoint(container: HTMLElement | null, event: { clientX?: number; clientY?: number; currentTarget: Element }) {
  const box = container?.getBoundingClientRect();
  if (!box) return { x: 0, y: 0 };
  if (typeof event.clientX === "number" && typeof event.clientY === "number" && (event.clientX !== 0 || event.clientY !== 0)) {
    return { x: event.clientX - box.left, y: event.clientY - box.top };
  }
  const target = event.currentTarget.getBoundingClientRect();
  return { x: target.left + target.width / 2 - box.left, y: target.top - box.top };
}

export function Tooltip({ tip, width, height, wide = false }: { tip: TooltipState | null; width: number; height?: number; wide?: boolean }) {
  if (!tip) return null;
  const flip = tip.x > width - (wide ? 300 : 240);
  // Près du bas du conteneur, l'infobulle s'ouvre vers le haut pour rester visible.
  const above = height !== undefined && tip.y > height * 0.6;
  return (
    <div
      role="status"
      className={`card pointer-events-none absolute z-20 animate-fade px-3 py-2 text-small shadow-lg ${wide ? "w-72" : "max-w-64"}`}
      style={{
        left: flip ? undefined : tip.x + 14,
        right: flip ? width - tip.x + 14 : undefined,
        top: above ? undefined : Math.max(0, tip.y - 12),
        bottom: above && height !== undefined ? Math.max(0, height - tip.y - 12) : undefined,
      }}
    >
      {tip.content}
    </div>
  );
}

/** Ligne libellé / valeur d'une infobulle. */
export function TipRow({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4">
      <span className="text-ink-2">{label}</span>
      <span className="font-medium text-ink tabular-nums">{value}</span>
    </div>
  );
}
