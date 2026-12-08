import { cn } from "../../lib/cn";
import { describeVintage, vintageLabel, vintageNeedsAttention } from "../../lib/records";

interface VintageNoteProps {
  value: number | null | undefined;
  indicatorYear: number | null | undefined;
  referenceYear: number | null | undefined;
  /** N'afficher la note que si le millésime demande l'attention (tableaux denses). */
  onlyIfNotable?: boolean;
  className?: string;
}

/** Année réelle d'une valeur. Signalée en clair quand elle diffère de l'année de référence. */
export function VintageNote({ value, indicatorYear, referenceYear, onlyIfNotable = false, className }: VintageNoteProps) {
  const vintage = describeVintage(value, indicatorYear, referenceYear);
  const label = vintageLabel(vintage);
  const notable = vintageNeedsAttention(vintage);
  if (label === null || (onlyIfNotable && !notable)) return null;
  return (
    <span className={cn(notable ? "font-medium text-fictive-text" : "text-ink-2", className)}>
      {notable && <span aria-hidden="true">⚠ </span>}
      {label}
    </span>
  );
}
