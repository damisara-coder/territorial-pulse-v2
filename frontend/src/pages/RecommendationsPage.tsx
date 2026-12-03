import { Link, useSearchParams } from "react-router";

import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { SourceNote } from "../components/data/SourceNote";
import { PageHeader } from "../components/layout/PageHeader";
import { RecommendationCard } from "../components/recommendations/RecommendationCard";
import { AsyncContent } from "../components/states/AsyncContent";
import { Panel } from "../components/ui/Panel";
import { Select } from "../components/ui/Select";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatScore } from "../lib/format";
import { presentPriority } from "../lib/indicatorCatalog";
import { endpoints } from "../services/endpoints";

/** Valeurs de priorité proposées à la Personne 2 (point A7) ; le filtre transmet la valeur exacte. */
const PRIORITY_OPTIONS = [
  { value: "", label: "Toutes les priorités" },
  { value: "high", label: "Priorité haute" },
  { value: "medium", label: "Priorité moyenne" },
  { value: "low", label: "Priorité basse" },
];

export function RecommendationsPage() {
  useDocumentTitle("Recommandations");
  const [params, setParams] = useSearchParams();
  const priority = params.get("priorite") ?? "";
  const result = useApiQuery(endpoints.recommendationsList({ priority: priority || undefined }));

  return (
    <>
      <PageHeader
        title="Recommandations"
        lead="Pistes d'action produites par le module d'analyse pour chaque territoire. Chacune indique le signal qui la justifie ; aucune n'est une décision automatique."
        actions={
          <>
            <AnalyticsFictiveBadge />
            <Select
            label="Priorité"
            value={priority}
            onChange={(event) => setParams(event.target.value ? { priorite: event.target.value } : {})}
            options={PRIORITY_OPTIONS}
            />
          </>
        }
      />
      <AsyncContent
        result={result}
        loadingShape="list"
        isEmpty={(data) => data.items.length === 0}
        empty={{
          title: "Aucune recommandation pour ce filtre",
          message: priority
            ? "Aucun territoire n'a de recommandation de cette priorité. Choisissez « Toutes les priorités »."
            : "Le module d'analyse n'a produit aucune recommandation pour la dernière période.",
        }}
      >
        {(data) => (
          <div className="flex flex-col gap-6">
            {data.items.map((item) => {
              const sorted = [...item.recommendations].sort(
                (a, b) => presentPriority(a.priority).order - presentPriority(b.priority).order,
              );
              return (
                <Panel
                  key={item.territory.territory_id}
                  title={item.territory.territory_name}
                  description={`Pulse Score ${formatScore(item.pulse_score) ?? "non disponible"}${item.pulse_score !== null ? " / 100" : ""}`}
                  actions={
                    <Link
                      to={`/territoires/${encodeURIComponent(item.territory.territory_id)}`}
                      className="text-small font-medium text-pulse-strong hover:underline"
                    >
                      Voir les indicateurs
                    </Link>
                  }
                >
                  <ul className="flex flex-col divide-y divide-line">
                    {sorted.map((rec) => (
                      <li key={rec.title} className="py-5 first:pt-0 last:pb-0">
                        <RecommendationCard recommendation={rec} />
                      </li>
                    ))}
                  </ul>
                </Panel>
              );
            })}
            <p className="text-caption text-ink-3">
              <SourceNote meta={data.meta} />
            </p>
          </div>
        )}
      </AsyncContent>
    </>
  );
}
