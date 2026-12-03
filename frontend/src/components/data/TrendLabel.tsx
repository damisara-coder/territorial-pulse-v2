import { cn } from "../../lib/cn";
import { formatSigned } from "../../lib/format";
import { presentTrend } from "../../lib/indicatorCatalog";
import type { Trend } from "../../types/contracts";

/**
 * Tendance fournie par le moteur : flèche + mot + variation signée (jamais la couleur seule).
 * Sans variation chiffrée, affiche « Tendance non calculable » plutôt qu'un faux « Stable ».
 */
export function TrendLabel({ trend }: { trend: Trend | null | undefined }) {
  const { label, symbol, tone, computed } = presentTrend(trend);
  const variation = computed ? formatSigned(trend?.variation) : null;
  return (
    <span
      className={cn(
        "inline-flex items-baseline gap-1.5 whitespace-nowrap",
        tone === "good" && "text-good-text",
        tone === "critical" && "text-critical-text",
        tone === "neutral" && "text-ink-2",
      )}
      title={
        computed
          ? `Tendance calculée par le module d'analyse${trend?.window ? ` sur ${trend.window}` : ""}.`
          : "Le module d'analyse ne peut pas calculer de tendance : les données ne couvrent qu'une période."
      }
    >
      <span aria-hidden="true">{symbol}</span>
      <span>{label}</span>
      {variation && <span className="tabular-nums">({variation})</span>}
    </span>
  );
}
