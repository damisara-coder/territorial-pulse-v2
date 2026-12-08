import type { ReactNode } from "react";

import { cn } from "../../lib/cn";

/** Encart d'information de lecture (pas une erreur). `caution` = précaution d'interprétation. */
export function Notice({ tone = "info", title, children }: { tone?: "info" | "caution"; title: string; children: ReactNode }) {
  return (
    <div
      className={cn(
        "animate-rise rounded-panel border px-4 py-3 text-small",
        tone === "info" ? "border-pulse-200 bg-pulse-wash" : "border-fictive bg-fictive-wash",
      )}
    >
      <p className={cn("font-semibold", tone === "info" ? "text-pulse-strong" : "text-fictive-text")}>{title}</p>
      <div className="mt-0.5 max-w-[80ch] text-ink">{children}</div>
    </div>
  );
}
