import type { ReactNode } from "react";

import type { QueryResult } from "../../hooks/useApiQuery";
import { EmptyState } from "./EmptyState";
import { ErrorState } from "./ErrorState";
import { LoadingState } from "./LoadingState";

interface AsyncContentProps<T> {
  result: QueryResult<T>;
  children: (data: T) => ReactNode;
  loadingShape?: "tiles" | "table" | "list" | "block";
  /** Les données sont-elles vides ? (ex. liste sans élément) */
  isEmpty?: (data: T) => boolean;
  empty?: { title: string; message?: ReactNode; action?: ReactNode };
  /** Contenu affiché quand aucune requête n'est lancée (status "idle"). */
  idle?: ReactNode;
}

/**
 * Point unique de gestion des états d'une requête :
 * chargement → erreur → vide → contenu. Si un rafraîchissement échoue alors que des
 * données sont déjà affichées, elles restent visibles avec un avertissement.
 */
export function AsyncContent<T>({
  result,
  children,
  loadingShape = "block",
  isEmpty,
  empty,
  idle = null,
}: AsyncContentProps<T>) {
  const { status, data, error, reload } = result;

  if (status === "idle") return <>{idle}</>;
  if (data === undefined) {
    if (status === "error") return <ErrorState error={error} onRetry={reload} />;
    return <LoadingState shape={loadingShape} />;
  }

  return (
    <>
      {status === "error" && <ErrorState error={error} onRetry={reload} compact />}
      {isEmpty?.(data) ? (
        <EmptyState
          title={empty?.title ?? "Aucune donnée pour cette sélection"}
          message={empty?.message}
          action={empty?.action}
        />
      ) : (
        children(data)
      )}
    </>
  );
}
