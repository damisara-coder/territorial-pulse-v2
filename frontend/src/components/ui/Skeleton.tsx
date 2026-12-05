import { cn } from "../../lib/cn";

/** Bloc de substitution pendant le chargement (masqué aux lecteurs d'écran). */
export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn("skeleton-shimmer rounded-control", className)} />;
}
