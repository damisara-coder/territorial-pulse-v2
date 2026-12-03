import { useSearchParams } from "react-router";

import { AnalyticsFictiveBadge } from "../components/data/AnalyticsFictiveBadge";
import { SourceNote } from "../components/data/SourceNote";
import { VintageNote } from "../components/data/VintageNote";
import { PageHeader } from "../components/layout/PageHeader";
import { AsyncContent } from "../components/states/AsyncContent";
import { EmptyState } from "../components/states/EmptyState";
import { MissingValue } from "../components/ui/MissingValue";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatScore } from "../lib/format";
import { formatIndicatorValue, getIndicator, orderIndicatorKeys } from "../lib/indicatorCatalog";
import { COMPARE_MAX, COMPARE_MIN, endpoints } from "../services/endpoints";
import type { CompareResponse } from "../types/contracts";

function parseIds(value: string | null): string[] {
  if (!value) return [];
  return [...new Set(value.split(",").map((id) => id.trim()).filter(Boolean))];
}

function Cell({ value }: { value: string | null }) {
  return value === null ? <MissingValue /> : <span className="font-medium text-ink">{value}</span>;
}

function CompareTable({ data }: { data: CompareResponse }) {
  const keys = orderIndicatorKeys(data.territories.flatMap((t) => Object.keys(t.indicators)));
  return (
    <Table caption={`Comparaison de ${data.territories.length} territoires, ${data.year ?? ""}`}>
      <thead>
        <tr>
          <Th>Indicateur</Th>
          {data.territories.map((t) => (
            <Th key={t.territory.territory_id} numeric>
              {t.territory.territory_name}
            </Th>
          ))}
        </tr>
      </thead>
      <tbody>
        <tr className="bg-pulse-wash">
          <Td>
            <span className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-ink">Pulse Score</span>
              <AnalyticsFictiveBadge />
            </span>
            <div className="text-caption text-ink-3">sur 100, relatif au panel de {data.meta.panel_size} territoires</div>
          </Td>
          {data.territories.map((t) => (
            <Td key={t.territory.territory_id} numeric>
              <Cell value={formatScore(t.analytics?.pulse_score)} />
            </Td>
          ))}
        </tr>
        {keys.map((key) => {
          const indicator = getIndicator(key);
          return (
            <tr key={key}>
              <Td>
                <span className="font-medium text-ink">{indicator.label}</span>
                {indicator.unit && <div className="text-caption text-ink-3">en {indicator.unit}</div>}
              </Td>
              {data.territories.map((t) => (
                <Td key={t.territory.territory_id} numeric>
                  <Cell value={formatIndicatorValue(key, t.indicators[key])} />
                  <VintageNote
                    onlyIfNotable
                    className="block text-caption"
                    value={t.indicators[key]}
                    indicatorYear={t.indicator_years[key]}
                    referenceYear={t.territory.year}
                  />
                </Td>
              ))}
            </tr>
          );
        })}
      </tbody>
    </Table>
  );
}

export function ComparePage() {
  useDocumentTitle("Comparer des territoires");
  const [params, setParams] = useSearchParams();
  const territories = useApiQuery(endpoints.territories());
  const selected = parseIds(params.get("ids"));
  const ready = selected.length >= COMPARE_MIN && selected.length <= COMPARE_MAX;
  const comparison = useApiQuery(ready ? endpoints.compare(selected) : null);

  const toggle = (territoryId: string) => {
    const next = selected.includes(territoryId) ? selected.filter((id) => id !== territoryId) : [...selected, territoryId];
    setParams(next.length > 0 ? { ids: next.join(",") } : {});
  };

  return (
    <>
      <PageHeader
        title="Comparer des territoires"
        lead={`Choisissez de ${COMPARE_MIN} à ${COMPARE_MAX} territoires pour comparer leur score et leurs indicateurs sur la même année.`}
      />
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_3fr]">
        <Panel title="Sélection">
          <AsyncContent
            result={territories}
            loadingShape="list"
            isEmpty={(data) => data.items.length === 0}
            empty={{ title: "Aucun territoire disponible" }}
          >
            {(data) => (
              <fieldset>
                <legend className="mb-2 text-small text-ink-2">
                  {selected.length} sélectionné{selected.length > 1 ? "s" : ""} sur {COMPARE_MAX} au maximum
                </legend>
                <ul className="flex flex-col gap-1">
                  {data.items.map((t) => {
                    const checked = selected.includes(t.territory_id);
                    const disabled = !checked && selected.length >= COMPARE_MAX;
                    return (
                      <li key={t.territory_id}>
                        <label className="flex cursor-pointer items-center gap-2 py-1 text-small has-[:disabled]:cursor-not-allowed has-[:disabled]:text-ink-3">
                          <input
                            type="checkbox"
                            className="size-4 accent-pulse"
                            checked={checked}
                            disabled={disabled}
                            onChange={() => toggle(t.territory_id)}
                          />
                          {t.territory_name}
                        </label>
                      </li>
                    );
                  })}
                </ul>
              </fieldset>
            )}
          </AsyncContent>
        </Panel>

        <Panel
          title="Comparaison"
          description="Les écarts se lisent ligne par ligne : chaque indicateur garde son unité, les échelles ne sont jamais mélangées."
          footnote={comparison.data && <SourceNote meta={comparison.data.meta} />}
        >
          <AsyncContent
            result={comparison}
            loadingShape="table"
            idle={
              <EmptyState
                title={selected.length < COMPARE_MIN ? "Choisissez au moins deux territoires" : `${COMPARE_MAX} territoires au maximum`}
                message={
                  selected.length < COMPARE_MIN
                    ? "Cochez les territoires à comparer dans la liste."
                    : "Décochez un territoire pour afficher la comparaison."
                }
              />
            }
          >
            {(data) => <CompareTable data={data} />}
          </AsyncContent>
        </Panel>
      </div>
    </>
  );
}
