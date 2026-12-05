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
        className="pointer-events-none invisible absolute top-full left-1/2 z-30 mt-2 w-72 -translate-x-1/2 rounded-control border border-line-strong bg-surface-3 px-3 py-2 text-caption font-normal text-ink opacity-0 shadow-xl transition-opacity duration-150 group-focus-within:visible group-focus-within:opacity-100 group-hover:visible group-hover:opacity-100"
      >
        {children}
      </span>
    </span>
  );
}
