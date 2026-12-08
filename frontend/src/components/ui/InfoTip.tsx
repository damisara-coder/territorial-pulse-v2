import type { ReactNode } from "react";

import { Icon } from "./Icon";

/** Petite aide contextuelle : visible au survol et au focus clavier (pas seulement en `title`). */
export function InfoTip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <span className="group relative inline-flex align-middle">
      <button type="button" className="rounded-full p-0.5 text-ink-3 transition-colors hover:text-pulse-strong focus-visible:text-pulse-strong" aria-label={label}>
        <Icon name="info" className="size-4" />
      </button>
      <span
        role="tooltip"
        className="pointer-events-none absolute top-full left-1/2 z-30 mt-2 hidden w-72 max-w-[calc(100vw-2rem)] -translate-x-1/2 animate-fade rounded-control border border-line-strong bg-surface-3 px-3 py-2 text-caption font-normal text-ink shadow-xl group-focus-within:block group-hover:block"
      >
        {children}
      </span>
    </span>
  );
}
