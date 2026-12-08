import { formatNumber } from "../lib/format";

export interface GroupedBarsSeries {
  id: string;
  name: string;
  color: string;
  values: Array<number | null>;
}

/** Barres groupées horizontales, même échelle 0–max pour toutes les lignes ; valeurs écrites. */
export function GroupedBars({ categories, series, max, unit }: { categories: string[]; series: GroupedBarsSeries[]; max: number; unit: string }) {
  return (
    <div className="flex flex-col gap-4">
      {categories.map((category, ci) => (
        <div key={category}>
          <p className="mb-1.5 text-small font-medium text-ink">{category}</p>
          <div className="flex flex-col gap-1">
            {series.map((serie, si) => {
              const value = serie.values[ci] ?? null;
              return (
                <div key={serie.id} className="grid grid-cols-[minmax(6rem,9rem)_1fr_3.5rem] items-center gap-3 text-small">
                  <span className="truncate text-ink-2">{serie.name}</span>
                  <div className={value === null ? "bg-hatch-missing h-3 rounded-full" : "h-3 overflow-hidden rounded-full bg-surface-3"} aria-hidden="true">
                    {value !== null && (
                      <div
                        className="h-full origin-left animate-rise rounded-full transition-[width] duration-700"
                        style={{ width: `${Math.max(0, Math.min(100, (value / (max || 1)) * 100))}%`, backgroundColor: serie.color, animationDelay: `${si * 90}ms` }}
                      />
                    )}
                  </div>
                  <span className="text-right font-medium tabular-nums text-ink" aria-label={`${serie.name}, ${category} : ${value === null ? "non mesuré" : `${formatNumber(value, 1)} ${unit}`}`}>
                    {value === null ? <span className="text-ink-3">n.m.</span> : formatNumber(value, 1)}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
