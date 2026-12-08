import type { ReactNode } from "react";

interface EmptyStateProps {
  title: string;
  message?: ReactNode;
  action?: ReactNode;
}

/** Absence de données : dit ce qui manque et ce que l'on peut faire. */
export function EmptyState({ title, message, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-panel border border-dashed border-line-strong bg-surface-2/40 p-5">
      <div>
        <p className="font-semibold text-ink">{title}</p>
        {message && <p className="mt-1 max-w-[68ch] text-small text-ink-2">{message}</p>}
      </div>
      {action}
    </div>
  );
}
