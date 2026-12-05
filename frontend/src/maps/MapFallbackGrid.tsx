import { cn } from "../lib/cn";
import { seqColor, stepOf, textOnStep } from "../lib/colors";
import { formatScore } from "../lib/format";
import type { RankingItem } from "../types/contracts";

interface MapFallbackGridProps {
  items: RankingItem[];
  reason: string | null;
  focusId: string | null;
  onFocus: (territoryId: string) => void;
  onOpen: (territoryId: string) => void;
}

/**
 * Remplace la carte tant que les limites géographiques ne sont pas disponibles.
 * Tuiles classées par rang, même rampe de couleur que la carte. Aucune position
 * géographique n'est suggérée : ce n'est pas une carte.
 */
export function MapFallbackGrid({ items, reason, focusId, onFocus, onOpen }: MapFallbackGridProps) {
  return (
    <div>
      <ul className="grid grid-cols-2 gap-2 sm:grid-cols-4" aria-label="Territoires classés par Pulse Score">
        {items.map((item, index) => {
          const step = stepOf(item.pulse_score, [0, 100]);
          const focused = item.territory_id === focusId;
          return (
            <li key={item.territory_id} className="animate-rise" style={{ animationDelay: `${index * 50}ms` }}>
              <button
                type="button"
                onClick={() => onFocus(item.territory_id)}
                onDoubleClick={() => onOpen(item.territory_id)}
                aria-pressed={focused}
                className={cn(
                  "flex h-24 w-full flex-col justify-between rounded-control p-3 text-left transition-transform duration-200 hover:-translate-y-0.5",
                  focused && "ring-2 ring-focus-strong ring-offset-2 ring-offset-surface",
                )}
                style={{ backgroundColor: seqColor(step), color: textOnStep(step) }}
              >
                <span className="text-caption font-semibold opacity-90">{item.position}</span>
                <span>
                  <span className="block truncate text-small font-semibold">{item.territory_name}</span>
                  <span className="text-lead font-semibold tabular-nums">{formatScore(item.pulse_score)}</span>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {reason && (
        <p className="mt-3 text-caption text-ink-3">
          Carte indisponible : {reason} Les tuiles ci-dessus, classées par rang, la remplacent sans suggérer de position géographique.
        </p>
      )}
    </div>
  );
}
