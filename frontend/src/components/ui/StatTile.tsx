import type { ReactNode } from "react";

import { cn } from "../../lib/cn";
import { MissingValue } from "./MissingValue";

interface StatTileProps {
  label: string;
  /** Élément affiché à droite du libellé (ex. mention « Scores fictifs »). */
  labelAside?: ReactNode;
  /** Valeur déjà formatée, ou null si non mesurée. */
  value: string | null;
  unit?: string;
  /** Contexte immédiat de la valeur : rang, année, échelle. */
  context?: ReactNode;
  /** Source, précaution. */
  footnote?: ReactNode;
  /** Chiffre principal de la page (Pulse Score). */
  primary?: boolean;
  missingReason?: string;
}

/** Indicateur clé : un libellé, une valeur, son contexte. */
export function StatTile({ label, labelAside, value, unit, context, footnote, primary = false, missingReason }: StatTileProps) {
  return (
    <div
      className={cn(
        "flex flex-col gap-2 rounded-panel border bg-surface p-5",
        primary ? "border-pulse-200 border-l-4 border-l-pulse" : "border-line",
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-small font-medium text-ink-2">{label}</p>
        {labelAside}
      </div>
      <p className="flex items-baseline gap-1.5">
        {value === null ? (
          <span className="text-lead">
            <MissingValue reason={missingReason} />
          </span>
        ) : (
          <>
            <span className={cn("font-semibold tracking-tight", primary ? "text-figure text-pulse-strong" : "text-display text-ink")}>
              {value}
            </span>
            {unit && <span className="text-small text-ink-2">{unit}</span>}
          </>
        )}
      </p>
      {context && <div className="text-small text-ink-2">{context}</div>}
      {footnote && <div className="mt-auto pt-1 text-caption text-ink-3">{footnote}</div>}
    </div>
  );
}
