import type { ReactNode } from "react";

import { cn } from "../lib/cn";
import { divergingFill } from "../lib/colors";
import { formatNumber } from "../lib/format";
import { signedPoints } from "../lib/stress";
import { Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

export interface DivergingRow {
  id: string;
  label: string;
  /** Variation signée (points) : négative = perte, positive = gain. */
  value: number;
  before?: number;
  after?: number;
  rankBefore?: number;
  rankAfter?: number;
  /** Ligne secondaire (ex. « Favorable »). */
  hint?: string;
  /** Contenu supplémentaire de l'infobulle. */
  tip?: ReactNode;
}

interface DivergingBarsProps {
  rows: DivergingRow[];
  /** Borne commune des barres (|variation| maximale), pour comparer d'un scénario à l'autre. */
  maxAbs: number;
  selectedId?: string | null;
  focusId?: string | null;
  onSelect?: (id: string) => void;
  /** Affiche score avant → après et rang avant → après. */
  showScores?: boolean;
  ariaLabel: string;
}

const ROW = 46;

/**
 * Barres divergentes autour de zéro : pertes à gauche (corail), gains à droite (teal), longueur
 * et intensité proportionnelles à la variation. Les lignes se réordonnent avec une transition
 * quand les valeurs changent (changement de scénario). Une variation nulle reste affichée (0).
 */
export function DivergingBars({ rows, maxAbs, selectedId = null, focusId = null, onSelect, showScores = false, ariaLabel }: DivergingBarsProps) {
  const { ref, width } = useElementWidth<HTMLDivElement>(640);
  const { tip, show, hide } = useTooltip();
  const order = [...rows].sort((a, b) => a.value - b.value);
  const scale = (v: number) => (maxAbs > 0 ? (Math.abs(v) / maxAbs) * 50 : 0);

  return (
    <div ref={ref} className="relative" onMouseLeave={hide}>
      <div className="mb-2 grid grid-cols-[minmax(0,9rem)_minmax(0,1fr)_4.5rem] gap-3 text-caption text-ink-3 sm:grid-cols-[minmax(0,11rem)_minmax(0,1fr)_5rem]">
        <span />
        <span className="flex justify-between">
          <span>← perte</span>
          <span>gain →</span>
        </span>
        <span className="text-right">Variation</span>
      </div>
      <ul role="list" aria-label={ariaLabel} className="relative" style={{ height: order.length * ROW }}>
        {rows.map((row) => {
          const index = order.indexOf(row);
          const fill = divergingFill(row.value, maxAbs);
          const selected = row.id === selectedId;
          const focused = row.id === focusId;
          const content = (
            <>
              <p className="mb-1 font-semibold text-ink">{row.label}</p>
              <p className="text-small tabular-nums">
                Variation : <span className={row.value < 0 ? "text-critical-text" : row.value > 0 ? "text-pulse-strong" : "text-ink-2"}>{signedPoints(row.value)}</span>
              </p>
              {row.before !== undefined && row.after !== undefined && (
                <p className="text-caption text-ink-2 tabular-nums">
                  Pulse Score {formatNumber(row.before, 1)} → {formatNumber(row.after, 1)}
                </p>
              )}
              {row.rankBefore !== undefined && row.rankAfter !== undefined && (
                <p className="text-caption text-ink-2 tabular-nums">
                  Rang {row.rankBefore} → {row.rankAfter}
                </p>
              )}
              {row.tip}
              {onSelect && <p className="mt-1 text-caption text-ink-3">Clic : conséquences détaillées</p>}
            </>
          );
          return (
            <li
              key={row.id}
              className="absolute inset-x-0 transition-transform duration-500 ease-out"
              style={{ transform: `translateY(${index * ROW}px)`, height: ROW }}
            >
              <button
                type="button"
                onClick={onSelect ? () => onSelect(row.id) : undefined}
                onMouseMove={(event) => {
                  const p = relativePoint(ref.current, event);
                  show(content, p.x, p.y);
                }}
                onFocus={(event) => {
                  const p = relativePoint(ref.current, event);
                  show(content, p.x, p.y);
                }}
                onBlur={hide}
                aria-pressed={onSelect ? selected : undefined}
                aria-label={`${row.label} : ${signedPoints(row.value)}${row.before !== undefined && row.after !== undefined ? `, Pulse Score ${formatNumber(row.before, 1)} puis ${formatNumber(row.after, 1)}` : ""}`}
                className={cn(
                  "grid h-full w-full grid-cols-[minmax(0,9rem)_minmax(0,1fr)_4.5rem] items-center gap-3 rounded-control px-1 text-left transition-colors sm:grid-cols-[minmax(0,11rem)_minmax(0,1fr)_5rem]",
                  onSelect ? "cursor-pointer hover:bg-surface-2" : "cursor-default",
                  selected && "bg-surface-2 ring-1 ring-focus",
                )}
              >
                <span className="min-w-0">
                  <span className={cn("block truncate text-small", focused ? "font-semibold text-focus-strong" : "text-ink")}>{row.label}</span>
                  {(row.hint || (showScores && row.before !== undefined)) && (
                    <span className="block truncate text-caption text-ink-3 tabular-nums">
                      {row.hint ??
                        `${formatNumber(row.before ?? 0, 1)} → ${formatNumber(row.after ?? 0, 1)}${row.rankBefore !== undefined ? ` · rang ${row.rankBefore} → ${row.rankAfter}` : ""}`}
                    </span>
                  )}
                </span>
                <span className="relative block h-3.5" aria-hidden="true">
                  <span className="absolute inset-y-[-6px] left-1/2 w-px bg-line-strong" />
                  <span
                    className="absolute inset-y-0 rounded-full transition-[left,width,background-color] duration-500 ease-out"
                    style={{
                      left: row.value < 0 ? `${50 - scale(row.value)}%` : "50%",
                      width: `${Math.max(row.value === 0 ? 0 : 0.6, scale(row.value))}%`,
                      backgroundColor: fill.background,
                    }}
                  />
                  {row.value === 0 && <span className="absolute top-1/2 left-1/2 size-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-ink-3" />}
                </span>
                <span className={cn("text-right text-small font-semibold tabular-nums", row.value < 0 ? "text-critical-text" : row.value > 0 ? "text-pulse-strong" : "text-ink-2")}>
                  {signedPoints(row.value)}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      <Tooltip tip={tip} width={width} />
    </div>
  );
}
