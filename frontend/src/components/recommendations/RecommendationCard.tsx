import { getIndicator, getScoreDimension } from "../../lib/indicatorCatalog";
import type { Recommendation } from "../../types/contracts";
import { PriorityBadge } from "../data/PriorityBadge";

/** Champs proposés à la Personne 2 (A3, A4) : affichés seulement s'ils sont présents. */
function readSignal(rec: Recommendation): string | null {
  return typeof rec["signal"] === "string" ? rec["signal"] : null;
}

function readEvidence(rec: Recommendation): string[] {
  const evidence = rec["evidence"];
  return Array.isArray(evidence) ? evidence.filter((item): item is string => typeof item === "string") : [];
}

function evidenceLabel(key: string): string {
  const indicator = getIndicator(key);
  return indicator.isUnknown ? getScoreDimension(key).label : indicator.label;
}

interface RecommendationCardProps {
  recommendation: Recommendation;
  /** Version courte (vue d'ensemble) : titre, priorité et justification. */
  compact?: boolean;
}

/** Une recommandation : ce qui est proposé, pourquoi, et les pistes à étudier. */
export function RecommendationCard({ recommendation, compact = false }: RecommendationCardProps) {
  const signal = readSignal(recommendation);
  const evidence = readEvidence(recommendation);

  return (
    <article className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <PriorityBadge priority={recommendation.priority} />
      </div>
      <h3 className="font-semibold text-ink">{recommendation.title}</h3>
      {signal && (
        <p className="text-small text-ink">
          <span className="text-ink-3">Signal détecté : </span>
          {signal}
        </p>
      )}
      {recommendation.reason && <p className="text-small text-ink-2">{recommendation.reason}</p>}
      {!compact && evidence.length > 0 && (
        <p className="text-small text-ink-2">
          <span className="text-ink-3">Indicateurs en cause : </span>
          {evidence.map(evidenceLabel).join(", ")}
        </p>
      )}
      {!compact && recommendation.actions.length > 0 && (
        <div className="text-small">
          <p className="text-ink-3">Pistes à étudier</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-ink">
            {recommendation.actions.map((action) => (
              <li key={action}>{action}</li>
            ))}
          </ul>
        </div>
      )}
    </article>
  );
}
