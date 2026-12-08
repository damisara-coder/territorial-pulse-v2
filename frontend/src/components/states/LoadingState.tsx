import { Skeleton } from "../ui/Skeleton";

interface LoadingStateProps {
  /** Forme approximative du contenu attendu, pour éviter un saut de mise en page. */
  shape?: "tiles" | "table" | "list" | "block";
  label?: string;
}

/** Chargement : silhouette du contenu + annonce pour les lecteurs d'écran. */
export function LoadingState({ shape = "block", label = "Chargement des données…" }: LoadingStateProps) {
  return (
    <div role="status" aria-live="polite" className="w-full">
      <span className="sr-only">{label}</span>
      {shape === "tiles" && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-32 rounded-panel" />
          ))}
        </div>
      )}
      {shape === "table" && (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-6 w-1/3" />
          {[0, 1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-8" />
          ))}
        </div>
      )}
      {shape === "list" && (
        <div className="flex flex-col gap-4">
          {[0, 1, 2].map((i) => (
            <div key={i} className="flex flex-col gap-2">
              <Skeleton className="h-5 w-2/3" />
              <Skeleton className="h-4 w-full" />
            </div>
          ))}
        </div>
      )}
      {shape === "block" && <Skeleton className="h-40" />}
    </div>
  );
}
