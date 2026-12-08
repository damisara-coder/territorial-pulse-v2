import { cn } from "../lib/cn";
import { divergingFill } from "../lib/colors";
import { formatNumber } from "../lib/format";
import { signedPoints, type ScenarioView } from "../lib/stress";
import type { StressTest } from "../types/contracts";
import { TipRow, Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

interface StressMatrixProps {
  stress: StressTest;
  scenarios: ScenarioView[];
  /** Territoires en lignes, dans l'ordre voulu. */
  territories: { id: string; name: string }[];
  maxAbs: number;
  focusId: string | null;
  selected?: { territoryId: string; scenarioKey: string } | null;
  onSelect: (territoryId: string, scenarioKey: string) => void;
  compact?: boolean;
}

/**
 * Matrice territoires × scénarios : chaque case porte la variation du Pulse Score calculée par
 * le moteur (pertes en corail, gains en teal, intensité selon l'ampleur). Le scénario favorable
 * est séparé visuellement. Clic ou Entrée sur une case : conséquences détaillées.
 */
export function StressMatrix({ stress, scenarios, territories, maxAbs, focusId, selected = null, onSelect, compact = false }: StressMatrixProps) {
  const { ref, width } = useElementWidth<HTMLDivElement>();
  const { tip, show, hide } = useTooltip();

  return (
    <div ref={ref} className="relative overflow-x-auto" onMouseLeave={hide}>
      <table className="w-full border-separate border-spacing-1 text-small">
        <caption className="sr-only">Variation du Pulse Score par territoire et par scénario du crash-test, en points</caption>
        <thead>
          <tr>
            <th scope="col" className="sr-only">
              Territoire
            </th>
            {scenarios.map((s) => (
              <th
                key={s.key}
                scope="col"
                className={cn("min-w-20 px-1 pb-1 text-left align-bottom text-caption font-medium", s.positive ? "text-pulse-strong" : "text-ink-2", s.positive && "border-l-2 border-pulse/50 pl-2")}
              >
                {s.positive && <span className="mb-0.5 block text-[10px] tracking-wide uppercase">Favorable</span>}
                <span className="block leading-tight">{s.label}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {territories.map((territory, rowIndex) => {
            const focused = territory.id === focusId;
            return (
              <tr key={territory.id} className="animate-rise" style={{ animationDelay: `${rowIndex * 35}ms` }}>
                <th scope="row" className={cn("pr-2 text-left font-normal whitespace-nowrap", focused ? "font-semibold text-focus-strong" : "text-ink")}>
                  {territory.name}
                </th>
                {scenarios.map((s) => {
                  const row = s.rows.find((r) => r.territory_id === territory.id);
                  const isSelected = selected?.territoryId === territory.id && selected.scenarioKey === s.key;
                  if (!row) {
                    return (
                      <td key={s.key} className="bg-hatch-missing h-10 rounded-[6px] px-2 text-center text-caption text-ink-3" aria-label={`${territory.name}, ${s.label} : non calculé`}>
                        n.c.
                      </td>
                    );
                  }
                  const fill = divergingFill(row.delta, maxAbs);
                  const channel = row.main_channel ? (stress.channels[row.main_channel]?.label ?? row.main_channel) : null;
                  const content = (
                    <>
                      <p className="font-semibold text-ink">{territory.name}</p>
                      <p className="mb-1 text-caption text-ink-2">
                        {s.label}
                        {s.positive ? " · favorable" : ""}
                      </p>
                      <TipRow label="Variation" value={signedPoints(row.delta)} />
                      <TipRow label="Pulse Score" value={`${formatNumber(row.tpi_before, 1)} → ${formatNumber(row.tpi_after, 1)}`} />
                      <TipRow label="Rang" value={`${row.rank_before} → ${row.rank_after}`} />
                      {channel && <TipRow label="Canal principal" value={channel} />}
                      <p className="mt-1 text-caption text-ink-3">Clic : conséquences détaillées</p>
                    </>
                  );
                  const open = (event: { clientX?: number; clientY?: number; currentTarget: Element }) => {
                    const p = relativePoint(ref.current, event);
                    show(content, p.x, p.y);
                  };
                  return (
                    <td
                      key={s.key}
                      tabIndex={0}
                      role="button"
                      aria-pressed={isSelected}
                      aria-label={`${territory.name}, ${s.label} : ${signedPoints(row.delta)}, rang ${row.rank_before} puis ${row.rank_after}`}
                      onMouseMove={open}
                      onFocus={open}
                      onBlur={hide}
                      onClick={() => onSelect(territory.id, s.key)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter" || event.key === " ") {
                          event.preventDefault();
                          onSelect(territory.id, s.key);
                        }
                      }}
                      className={cn(
                        "cursor-pointer rounded-[6px] px-2 text-center font-medium tabular-nums outline-none transition-[box-shadow,transform] duration-150 hover:scale-[1.05] focus-visible:shadow-[0_0_0_2px_var(--color-ink)]",
                        compact ? "h-8 text-caption" : "h-10",
                        isSelected && "shadow-[0_0_0_2px_var(--color-focus-strong)]",
                        !isSelected && focused && "shadow-[0_0_0_1px_var(--color-focus)]",
                      )}
                      style={{ backgroundColor: fill.background, color: fill.color }}
                    >
                      {row.delta === 0 ? "0" : `${row.delta > 0 ? "+" : "−"}${formatNumber(Math.abs(row.delta), 1)}`}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
      <Tooltip tip={tip} width={width} />
    </div>
  );
}

/** Légende divergente : pertes (corail) ← 0 → gains (teal), bornes en points. */
export function DivergingLegend({ maxAbs }: { maxAbs: number }) {
  const steps = [4, 3, 2, 1, 0];
  const fmt = (v: number) => formatNumber(v, 0) ?? "";
  return (
    <div className="flex flex-wrap items-center gap-3 text-caption text-ink-2">
      <span>Variation du Pulse Score (points)</span>
      <span className="flex items-end gap-0.5">
        {steps.map((s) => (
          <span key={`l${s}`} className="h-2.5 w-7 rounded-sm" style={{ backgroundColor: divergingFill(-((s + 0.5) / 5) * maxAbs, maxAbs).background }} />
        ))}
        <span className="mx-0.5 h-2.5 w-4 rounded-sm bg-surface-3" title="0 : aucun choc ressenti" />
        {[0, 1, 2, 3, 4].map((s) => (
          <span key={`g${s}`} className="h-2.5 w-7 rounded-sm" style={{ backgroundColor: divergingFill(((s + 0.5) / 5) * maxAbs, maxAbs).background }} />
        ))}
      </span>
      <span className="tabular-nums text-ink-3">
        −{fmt(maxAbs)} · 0 · +{fmt(maxAbs)}
      </span>
      <span className="text-ink-3">Corail : perte · Teal : gain · Gris : 0 (aucun choc ressenti)</span>
    </div>
  );
}
