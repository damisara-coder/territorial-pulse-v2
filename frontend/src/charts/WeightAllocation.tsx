import { cn } from "../lib/cn";
import { componentRows } from "../lib/analytics";
import { formatNumber, formatScore } from "../lib/format";

interface WeightAllocationProps {
  scores: Record<string, number | null>;
  weights: Record<string, number>;
  /** Couverture déclarée par le moteur (part du poids mesurée, 0–1). */
  coverage: number | null;
}

/**
 * Répartition des poids du Pulse Score : chaque segment a la largeur du poids prévu par
 * le moteur ; plein = composante mesurée (avec son score), hachuré = non mesurée.
 * Aucune contribution n'est recalculée : on montre les poids et les scores fournis.
 */
export function WeightAllocation({ scores, weights, coverage }: WeightAllocationProps) {
  const rows = componentRows(scores, weights);
  return (
    <div>
      <div className="flex h-11 overflow-hidden rounded-control" role="img" aria-label="Poids des composantes du Pulse Score, mesurées et non mesurées">
        {rows.map((row, index) => {
          const measured = row.score !== null;
          return (
            <div
              key={row.key}
              className={cn(
                "flex min-w-0 origin-left animate-rise flex-col justify-center overflow-hidden border-r-2 border-surface px-2 last:border-r-0",
                measured ? "bg-pulse text-on-strong" : "bg-hatch-missing text-ink-3",
              )}
              style={{ width: `${(row.weight ?? 0) * 100}%`, animationDelay: `${index * 80}ms` }}
              title={`${row.label} : poids ${formatNumber((row.weight ?? 0) * 100, 0)} %, ${measured ? `score ${formatScore(row.score)}` : "non mesurée"}`}
            >
              <span className="truncate text-caption font-semibold">{formatNumber((row.weight ?? 0) * 100, 0)} %</span>
              <span className="truncate text-[11px] opacity-90">{measured ? formatScore(row.score) : "n.m."}</span>
            </div>
          );
        })}
      </div>
      <ul className="mt-3 grid gap-x-5 gap-y-1.5 text-small sm:grid-cols-2">
        {rows.map((row) => (
          <li key={row.key} className="flex items-center gap-2">
            <span className={cn("size-3 shrink-0 rounded-sm", row.score !== null ? "bg-pulse" : "bg-hatch-missing outline outline-1 outline-line-strong")} />
            <span className="text-ink">{row.label}</span>
            <span className="ml-auto text-ink-3 tabular-nums">
              {row.score !== null ? `score ${formatScore(row.score)}` : "non mesurée"}
            </span>
          </li>
        ))}
      </ul>
      {coverage !== null && (
        <p className="mt-3 text-small text-ink-2">
          <span className="font-semibold text-ink">{formatNumber(coverage * 100, 0)} %</span> du poids de l'indice repose sur des
          composantes mesurées (couverture déclarée par le module d'analyse).
        </p>
      )}
    </div>
  );
}
