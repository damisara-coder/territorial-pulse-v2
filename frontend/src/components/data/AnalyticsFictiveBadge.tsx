import { useDataStatus } from "../../context/DataStatusContext";
import { Badge } from "../ui/Badge";

/**
 * Mention posée sur chaque élément issu du module d'analyse (score, rang, tendance,
 * recommandations) quand les indicateurs sont réels mais les analyses fictives.
 * Évite qu'un score fictif soit lu comme un résultat à côté de chiffres réels.
 */
export function AnalyticsFictiveBadge() {
  const { nature } = useDataStatus();
  if (nature?.level !== "mixed") return null;
  return (
    <Badge tone="fictive">
      Scores fictifs
    </Badge>
  );
}
