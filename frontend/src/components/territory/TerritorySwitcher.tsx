import { useCallback } from "react";

import { useArrowNavigation } from "../../context/Presentation";
import { cn } from "../../lib/cn";
import { formatRank } from "../../lib/format";
import { neighbors } from "../../lib/insights";
import { Icon } from "../ui/Icon";

export interface SwitcherItem {
  id: string;
  name: string;
  /** Rang du moteur, affiché dans la liste. */
  position: number | null;
}

/**
 * Navigation entre territoires dans l'ordre du classement : précédent, suivant (en boucle)
 * et sélection directe. Les flèches ← → du clavier font de même si `keyboard` est actif.
 */
export function TerritorySwitcher({
  items,
  currentId,
  onSelect,
  keyboard = false,
  className,
}: {
  items: readonly SwitcherItem[];
  currentId: string | null;
  onSelect: (id: string) => void;
  keyboard?: boolean;
  className?: string;
}) {
  const order = items.map((item) => item.id);
  const { prev, next, index } = neighbors(order, currentId ?? "");
  const goPrev = useCallback(() => prev && onSelect(prev), [prev, onSelect]);
  const goNext = useCallback(() => next && onSelect(next), [next, onSelect]);
  useArrowNavigation(keyboard && index >= 0, goPrev, goNext);
  const name = (id: string | null) => items.find((item) => item.id === id)?.name ?? "";

  const arrow = "inline-flex size-9 shrink-0 items-center justify-center rounded-control border border-line text-ink-2 transition-all hover:border-line-strong hover:bg-surface-2 hover:text-ink active:scale-95 disabled:opacity-40";
  return (
    <nav aria-label="Changer de territoire" className={cn("flex items-center gap-2", className)}>
      <button type="button" onClick={goPrev} disabled={!prev} className={arrow} aria-label={prev ? `Territoire précédent : ${name(prev)}` : "Territoire précédent"} title={prev ? `Précédent : ${name(prev)}${keyboard ? " (←)" : ""}` : undefined}>
        <Icon name="back" />
      </button>
      <label className="sr-only" htmlFor="territory-switcher">
        Choisir un territoire
      </label>
      <select
        id="territory-switcher"
        value={currentId ?? ""}
        onChange={(event) => onSelect(event.target.value)}
        className="h-9 min-w-0 flex-1 rounded-control border border-line bg-surface-2 px-3 text-small text-ink transition-colors hover:border-line-strong focus-visible:outline-2 focus-visible:outline-focus"
      >
        {index < 0 && <option value="">Choisir un territoire</option>}
        {items.map((item) => (
          <option key={item.id} value={item.id}>
            {item.position !== null ? `${formatRank(item.position)} · ` : ""}
            {item.name}
          </option>
        ))}
      </select>
      <button type="button" onClick={goNext} disabled={!next} className={arrow} aria-label={next ? `Territoire suivant : ${name(next)}` : "Territoire suivant"} title={next ? `Suivant : ${name(next)}${keyboard ? " (→)" : ""}` : undefined}>
        <Icon name="arrow" />
      </button>
      {index >= 0 && (
        <span className="hidden text-caption text-ink-3 tabular-nums sm:inline">
          {index + 1}/{items.length}
        </span>
      )}
    </nav>
  );
}
