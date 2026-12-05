import type { ReactNode } from "react";

import { cn } from "../../lib/cn";

export type BadgeTone = "neutral" | "pulse" | "critical" | "serious" | "good" | "fictive";

const TONES: Record<BadgeTone, string> = {
  neutral: "border-line-strong bg-surface-2 text-ink-2",
  pulse: "border-pulse-200 bg-pulse-wash text-pulse-strong",
  critical: "border-critical/40 bg-critical-wash text-critical-text",
  serious: "border-serious/60 bg-fictive-wash text-fictive-text",
  good: "border-good/40 bg-good-wash text-good-text",
  fictive: "border-fictive bg-fictive-wash text-fictive-text",
};

/** Étiquette textuelle. La couleur n'est jamais le seul porteur de sens : le texte suffit. */
export function Badge({ tone = "neutral", children, className }: { tone?: BadgeTone; children: ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-control border px-2 py-0.5 text-caption font-medium whitespace-nowrap",
        TONES[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
