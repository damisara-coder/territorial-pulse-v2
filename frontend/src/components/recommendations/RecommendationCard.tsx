import { describeEvidence } from "../../lib/analytics";
import type { Recommendation } from "../../types/contracts";
import { PriorityBadge } from "../data/PriorityBadge";

/** Champ proposé à la Personne 2 (A3) : affiché seulement s'il est présent. */
function readSignal(rec: Recommendation): string | null {
  return typeof rec["signal"] === "string" ? rec["signal"] : null;
}

interface RecommendationCardProps {
  recommendation: Recommendation;
  /** Version courte (vue d'ensemble) : titre, priorité et justification. */
  compact?: boolean;
}

/** Une recommandation : ce qui est proposé, pourquoi (règle et valeurs), et les pistes à étudier. */
export function RecommendationCard({ recommendation, compact = false }: RecommendationCardProps) {
  const signal = readSignal(recommendation);
  const evidence = describeEvidence(recommendation.evidence);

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
      {!compact && recommendation.rule && (
        <p className="text-small text-ink-2">
          <span className="text-ink-3">Règle déclenchée : </span>
          {recommendation.rule}
        </p>
      )}
      {!compact && evidence.length > 0 && (
        <div className="text-small">
          <p className="text-ink-3">Valeurs qui la justifient</p>
          <dl className="mt-1 grid gap-x-4 gap-y-0.5 sm:grid-cols-[auto_1fr]">
            {evidence.map((item) => (
              <div key={item.label} className="contents">
                <dt className="text-ink-2">{item.label}</dt>
                <dd className="font-medium text-ink tabular-nums">{item.value || "—"}</dd>
              </div>
            ))}
          </dl>
        </div>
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
      {!compact && recommendation.disclaimer && <p className="text-caption text-ink-3">{recommendation.disclaimer}</p>}
    </article>
  );
}
