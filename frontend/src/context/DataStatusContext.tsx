/**
 * État global des sources de données (GET /api/health), partagé par toute l'interface.
 * Sert au badge « Données fictives » et au bandeau d'avertissement.
 * Rafraîchi quand la fenêtre reprend le focus.
 */

import { createContext, useContext, useEffect, useMemo, type ReactNode } from "react";

import { useApiQuery, type QueryResult } from "../hooks/useApiQuery";
import { summarizeDataNature, type DataNatureSummary } from "../lib/dataNature";
import { endpoints } from "../services/endpoints";
import type { HealthResponse } from "../types/contracts";

interface DataStatusValue {
  health: QueryResult<HealthResponse>;
  /** null tant que l'état n'est pas connu. */
  nature: DataNatureSummary | null;
}

const DataStatusContext = createContext<DataStatusValue | null>(null);

export function DataStatusProvider({ children }: { children: ReactNode }) {
  const health = useApiQuery(endpoints.health());
  const { reload } = health;

  useEffect(() => {
    window.addEventListener("focus", reload);
    return () => window.removeEventListener("focus", reload);
  }, [reload]);

  const nature = useMemo(
    () => (health.data ? summarizeDataNature(health.data.territorial_data, health.data.analytics) : null),
    [health.data],
  );

  return <DataStatusContext.Provider value={{ health, nature }}>{children}</DataStatusContext.Provider>;
}

export function useDataStatus(): DataStatusValue {
  const value = useContext(DataStatusContext);
  if (value === null) throw new Error("useDataStatus doit être utilisé dans <DataStatusProvider>.");
  return value;
}
