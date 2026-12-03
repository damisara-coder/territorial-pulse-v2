import { formatSigned } from "../../lib/format";
import { presentTrend } from "../../lib/indicatorCatalog";
import { cn } from "../../lib/cn";
import type { Trend } from "../../types/contracts";

/** Tendance fournie par l'Analytics : flèche + mot + variation signée (jamais la couleur seule). */
export function TrendLabel({ trend }: { trend: Trend | null | undefined }) {
  const { label, symbol, tone } = presentTrend(trend?.direction);
  const variation = formatSigned(trend?.variation);
  return (
    <span
      className={cn(
        "inline-flex items-baseline gap-1.5 whitespace-nowrap",
        tone === "good" && "text-good-text",
        tone === "critical" && "text-critical-text",
        tone === "neutral" && "text-ink-2",
      )}
      title="Tendance calculée par le module d'analyse sur la dernière période disponible."
    >
      <span aria-hidden="true">{symbol}</span>
      <span>{label}</span>
      {variation && <span className="tabular-nums">({variation})</span>}
    </span>
  );
}
