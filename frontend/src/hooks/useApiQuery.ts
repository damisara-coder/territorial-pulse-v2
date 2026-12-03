/**
 * Chargement d'une requête API avec états explicites et cache mémoire.
 *
 * - status : "idle" (aucune requête), "loading" (première charge), "success", "error".
 * - Cache par clé (URL) : revenir sur une page affiche immédiatement les dernières
 *   données connues, puis les rafraîchit en arrière-plan (isRefreshing).
 * - La requête précédente est annulée quand la clé change ou que le composant disparaît.
 */

import { useCallback, useEffect, useState } from "react";

import { isAbortError } from "../services/apiClient";
import type { ApiQuery } from "../services/endpoints";

const cache = new Map<string, unknown>();

/** Vide le cache (ex. après un changement de source côté serveur). */
export function clearApiCache(): void {
  cache.clear();
}

export type QueryStatus = "idle" | "loading" | "success" | "error";

export interface QueryResult<T> {
  status: QueryStatus;
  data: T | undefined;
  error: unknown;
  /** Une requête est en cours alors que des données sont déjà affichées. */
  isRefreshing: boolean;
  reload: () => void;
}

interface InternalState {
  key: string | null;
  status: QueryStatus;
  data: unknown;
  error: unknown;
  fetching: boolean;
}

function initialState(key: string | null): InternalState {
  if (key === null) return { key, status: "idle", data: undefined, error: null, fetching: false };
  if (cache.has(key)) return { key, status: "success", data: cache.get(key), error: null, fetching: true };
  return { key, status: "loading", data: undefined, error: null, fetching: true };
}

export function useApiQuery<T>(query: ApiQuery<T> | null): QueryResult<T> {
  const key = query?.key ?? null;
  const [nonce, setNonce] = useState(0);
  const [stored, setStored] = useState<InternalState>(() => initialState(key));

  // Changement de clé : on repart de l'état initial de la nouvelle clé (motif React
  // « ajuster l'état quand une prop change », sans effet supplémentaire).
  let state = stored;
  if (stored.key !== key) {
    state = initialState(key);
    setStored(state);
  }

  useEffect(() => {
    if (query === null || key === null) return;
    const controller = new AbortController();
    setStored((current) => (current.key === key ? { ...current, fetching: true } : current));

    query.run(controller.signal).then(
      (data) => {
        cache.set(key, data);
        setStored({ key, status: "success", data, error: null, fetching: false });
      },
      (error: unknown) => {
        if (isAbortError(error)) return;
        setStored((current) => ({
          key,
          status: "error",
          data: current.key === key ? current.data : undefined,
          error,
          fetching: false,
        }));
      },
    );

    return () => controller.abort();
    // La requête est identifiée par sa clé : un nouvel objet `query` de même clé ne relance rien.
  }, [key, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);

  return {
    status: state.status,
    data: state.data as T | undefined,
    error: state.error,
    isRefreshing: state.fetching && state.data !== undefined,
    reload,
  };
}
