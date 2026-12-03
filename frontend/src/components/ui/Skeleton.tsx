import { cn } from "../../lib/cn";

/** Bloc de substitution pendant le chargement (masqué aux lecteurs d'écran). */
export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn("animate-pulse rounded-control bg-line", className)} />;
}
