import { useId, type ReactNode } from "react";

import { cn } from "../../lib/cn";

interface PanelProps {
  title?: string;
  /** Phrase qui dit ce que le lecteur doit retenir du contenu. */
  description?: ReactNode;
  actions?: ReactNode;
  /** Note de bas de panneau : sources, période, précautions. */
  footnote?: ReactNode;
  children: ReactNode;
  className?: string;
}

/** Bloc de contenu titré. Bordure fine, pas d'ombre : la hiérarchie vient de la typographie. */
export function Panel({ title, description, actions, footnote, children, className }: PanelProps) {
  const titleId = useId();
  return (
    <section
      aria-labelledby={title ? titleId : undefined}
      className={cn("rounded-panel border border-line bg-surface", className)}
    >
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 px-5 pt-5">
          <div className="max-w-[68ch]">
            {title && (
              <h2 id={titleId} className="text-lead font-semibold text-ink">
                {title}
              </h2>
            )}
            {description && <p className="mt-1 text-small text-ink-2">{description}</p>}
          </div>
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className="px-5 py-5">{children}</div>
      {footnote && <footer className="border-t border-line px-5 py-3 text-caption text-ink-3">{footnote}</footer>}
    </section>
  );
}
