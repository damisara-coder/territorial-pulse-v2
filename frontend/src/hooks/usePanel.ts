import { useMemo } from "react";

import { endpoints } from "../services/endpoints";
import type { DashboardResponse, TerritorySummary } from "../types/contracts";
import { useApiQuery, type QueryResult } from "./useApiQuery";

export interface PanelData {
  /** Territoires disponibles (GET /api/territories). */
  territories: QueryResult<{ items: TerritorySummary[] }>;
  /** Dashboard de chaque territoire, dernière année (GET /api/dashboard/{id}). */
  rows: QueryResult<DashboardResponse[]>;
}

/** Toutes les données du panel nécessaires aux vues transversales (carte, heatmap, nuage de points…). */
export function usePanel(): PanelData {
  const territories = useApiQuery(endpoints.territories());
  const ids = useMemo(
    () => (territories.data?.items ?? []).map((t) => t.territory_id).sort(),
    [territories.data],
  );
  const rows = useApiQuery(ids.length > 0 ? endpoints.panel(ids) : null);
  return { territories, rows };
}
