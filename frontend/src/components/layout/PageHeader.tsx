import type { ReactNode } from "react";

export interface ContextItem {
  label: string;
  value: ReactNode;
}

interface PageHeaderProps {
  title: string;
  lead?: ReactNode;
  /** Repères de lecture : territoire, période, date de mise à jour. */
  context?: ContextItem[];
  actions?: ReactNode;
}

export function PageHeader({ title, lead, context, actions }: PageHeaderProps) {
  return (
    <div className="mb-8 flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-[68ch]">
          <h1 className="text-display font-semibold tracking-tight text-ink">{title}</h1>
          {lead && <p className="mt-2 text-lead text-ink-2">{lead}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-end gap-3">{actions}</div>}
      </div>
      {context && context.length > 0 && (
        <dl className="flex flex-wrap gap-x-8 gap-y-2 text-small">
          {context.map((item) => (
            <div key={item.label} className="flex gap-2">
              <dt className="text-ink-3">{item.label}</dt>
              <dd className="font-medium text-ink">{item.value}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}
