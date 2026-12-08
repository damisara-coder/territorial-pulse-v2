import { Link } from "react-router";

import { useDataStatus } from "../../context/DataStatusContext";
import { cn } from "../../lib/cn";
import { Skeleton } from "../ui/Skeleton";

/**
 * Nature des données affichées, toujours visible dans l'en-tête.
 * Fictif → pastille hachurée + libellé ; réel → pastille verte + libellé.
 * Le libellé porte le sens : la couleur et la texture ne font que le renforcer.
 */
export function DataNatureBadge() {
  const { health, nature } = useDataStatus();

  if (nature === null) {
    if (health.status === "error") {
      return (
        <Link to="/methodologie" className="inline-flex items-center gap-2 rounded-control border border-critical/40 bg-critical-wash px-2.5 py-1 text-small font-medium text-critical-text">
          API injoignable
        </Link>
      );
    }
    return <Skeleton className="h-7 w-44" />;
  }

  const warning = nature.level === "fictive" || nature.level === "mixed" || nature.level === "undeclared";

  return (
    <Link
      to="/methodologie"
      title={nature.description}
      className={cn(
        "inline-flex items-center gap-2 rounded-control border px-2.5 py-1 text-small font-medium whitespace-nowrap",
        warning && "border-fictive bg-fictive-wash text-fictive-text",
        nature.level === "real" && "border-good/40 bg-good-wash text-good-text",
        nature.level === "unavailable" && "border-critical/40 bg-critical-wash text-critical-text",
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          "size-3 shrink-0 rounded-[3px]",
          warning && "bg-hatch-fictive outline outline-1 outline-fictive",
          nature.level === "real" && "rounded-full bg-good",
          nature.level === "unavailable" && "bg-critical",
        )}
      />
      {nature.label}
      <span className="sr-only">. {nature.description} Voir la provenance des données.</span>
    </Link>
  );
}
