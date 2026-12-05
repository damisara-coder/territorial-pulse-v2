import { useMemo, useState } from "react";

import { Icon } from "../components/ui/Icon";
import { cn } from "../lib/cn";
import { formatScore } from "../lib/format";
import type { RankingItem } from "../types/contracts";

export type RankingSort = "rank" | "score" | "name";

const SORTS: Array<{ value: RankingSort; label: string }> = [
  { value: "rank", label: "Rang" },
  { value: "score", label: "Score" },
  { value: "name", label: "Nom" },
];

const ROW = 52;

interface RankingChartProps {
  items: RankingItem[];
  /** Profil (typologie du moteur) de chaque territoire, pour l'afficher et filtrer. */
  profiles: Record<string, string | null>;
  profileFilter: string | null;
  focusId: string | null;
  onFocus: (territoryId: string) => void;
  onOpen: (territoryId: string) => void;
}

/**
 * Classement interactif : barre du Pulse Score (échelle fixe 0–100), rang du moteur et
 * bande des rangs possibles. Les lignes glissent vers leur nouvelle place quand on change
 * le tri ou le filtre ; le territoire en focus est en violet.
 */
export function RankingChart({ items, profiles, profileFilter, focusId, onFocus, onOpen }: RankingChartProps) {
  const [sort, setSort] = useState<RankingSort>("rank");
  const total = items.length;

  const ordered = useMemo(() => {
    const visible = profileFilter ? items.filter((i) => profiles[i.territory_id] === profileFilter) : items;
    return [...visible].sort((a, b) => {
      if (sort === "score") return b.pulse_score - a.pulse_score;
      if (sort === "name") return a.territory_name.localeCompare(b.territory_name, "fr");
      return a.position - b.position;
    });
  }, [items, profiles, profileFilter, sort]);

  const slot = new Map(ordered.map((item, index) => [item.territory_id, index]));

  return (
    <div>
      <div className="mb-3 flex items-center gap-1 text-small" role="group" aria-label="Trier le classement">
        <span className="mr-1 text-ink-3">Trier par</span>
        {SORTS.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={sort === option.value}
            onClick={() => setSort(option.value)}
            className={cn(
              "rounded-control px-2.5 py-1 transition-colors",
              sort === option.value ? "bg-surface-3 text-ink" : "text-ink-2 hover:bg-surface-2 hover:text-ink",
            )}
          >
            {option.label}
          </button>
        ))}
      </div>

      <ol className="relative" style={{ height: ordered.length * ROW }} aria-label="Classement des territoires selon le Pulse Score">
        {items.map((item) => {
          const index = slot.get(item.territory_id);
          const hidden = index === undefined;
          const focused = item.territory_id === focusId;
          const low = item.rank_interval?.[0] ?? item.position;
          const high = item.rank_interval?.[1] ?? item.position;
          return (
            <li
              key={item.territory_id}
              aria-hidden={hidden}
              className={cn(
                "absolute inset-x-0 transition-[transform,opacity] duration-500 ease-out",
                hidden ? "pointer-events-none opacity-0" : "opacity-100",
              )}
              style={{ transform: `translateY(${(index ?? 0) * ROW}px)`, height: ROW }}
            >
              <div
                className={cn(
                  "group grid h-full grid-cols-[2rem_minmax(7rem,10rem)_1fr_auto] items-center gap-3 rounded-control px-2 transition-colors sm:grid-cols-[2rem_minmax(8rem,11rem)_1fr_7.5rem_auto]",
                  focused ? "bg-focus-wash" : "hover:bg-surface-2",
                )}
              >
                <span className={cn("text-right font-semibold tabular-nums", focused ? "text-focus-strong" : "text-ink-2")}>{item.position}</span>
                <button
                  type="button"
                  tabIndex={hidden ? -1 : 0}
                  onClick={() => onFocus(item.territory_id)}
                  className="min-w-0 text-left"
                  aria-pressed={focused}
                >
                  <span className={cn("block truncate font-medium", focused ? "text-focus-strong" : "text-ink")}>{item.territory_name}</span>
                  {profiles[item.territory_id] && <span className="block truncate text-caption text-ink-3">{profiles[item.territory_id]}</span>}
                </button>
                <div className="flex min-w-0 items-center gap-3">
                  <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-surface-3" aria-hidden="true">
                    <div
                      className={cn("h-full rounded-full transition-[width] duration-700 ease-out", focused ? "bg-focus" : "bg-pulse")}
                      style={{ width: `${Math.max(0, Math.min(100, item.pulse_score))}%` }}
                    />
                  </div>
                  <span className="w-10 text-right font-semibold tabular-nums text-ink">{formatScore(item.pulse_score)}</span>
                </div>
                {/* Bande des rangs possibles : 1 à gauche, dernier à droite. */}
                <div
                  className="relative hidden h-4 sm:block"
                  title={low === high ? "Rang stable quels que soient les poids" : `Rang possible : ${low} à ${high}`}
                  aria-label={low === high ? "Rang stable" : `Rang possible de ${low} à ${high}`}
                >
                  <div className="absolute inset-x-0 top-1/2 h-px bg-line-strong" />
                  <div
                    className={cn("absolute top-1/2 h-2 -translate-y-1/2 rounded-full", focused ? "bg-focus/50" : "bg-pulse/45")}
                    style={{ left: `${((low - 1) / Math.max(1, total - 1)) * 100}%`, width: `max(0.5rem, ${((high - low) / Math.max(1, total - 1)) * 100}%)` }}
                  />
                  <div
                    className={cn("absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-surface", focused ? "bg-focus-strong" : "bg-pulse-strong")}
                    style={{ left: `${((item.position - 1) / Math.max(1, total - 1)) * 100}%` }}
                  />
                </div>
                <button
                  type="button"
                  tabIndex={hidden ? -1 : 0}
                  onClick={() => onOpen(item.territory_id)}
                  className="rounded-control p-1.5 text-ink-3 opacity-70 transition hover:bg-surface-3 hover:text-ink group-hover:opacity-100"
                  aria-label={`Ouvrir la fiche de ${item.territory_name}`}
                  title="Ouvrir la fiche"
                >
                  <Icon name="arrow" />
                </button>
              </div>
            </li>
          );
        })}
      </ol>
      {ordered.length === 0 && <p className="text-small text-ink-2">Aucun territoire classé pour ce profil.</p>}
    </div>
  );
}
