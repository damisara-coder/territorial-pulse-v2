import { formatScore } from "../lib/format";

/**
 * Barre horizontale d'un score 0–100 (échelle fixe : les barres restent comparables
 * d'une ligne à l'autre). La valeur est toujours écrite : la longueur ne porte pas seule le sens.
 */
export function ScoreBar({ value, emphasis = false }: { value: number; emphasis?: boolean }) {
  const width = Math.max(0, Math.min(100, value));
  return (
    <div className="flex min-w-36 items-center gap-3">
      <div className="h-2.5 flex-1 rounded-full bg-line" aria-hidden="true">
        <div className={emphasis ? "h-full rounded-full bg-pulse-strong" : "h-full rounded-full bg-pulse"} style={{ width: `${width}%` }} />
      </div>
      <span className="w-10 text-right font-medium tabular-nums text-ink">{formatScore(value)}</span>
    </div>
  );
}
