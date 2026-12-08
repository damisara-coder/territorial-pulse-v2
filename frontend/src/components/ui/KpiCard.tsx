import type { ReactNode } from "react";

import { AnimatedNumber } from "./AnimatedNumber";

interface KpiCardProps {
  label: string;
  value: number | null;
  format: (value: number) => string;
  suffix?: string;
  hint?: ReactNode;
  delay?: number;
}

/** Indicateur clé animé à l'apparition. Valeur absente = « non disponible », jamais 0. */
export function KpiCard({ label, value, format, suffix, hint, delay = 0 }: KpiCardProps) {
  return (
    <div className="card flex animate-rise flex-col gap-1.5 p-4 transition-transform duration-200 hover:-translate-y-0.5" style={{ animationDelay: `${delay * 70}ms` }}>
      <p className="text-caption font-medium text-ink-3">{label}</p>
      <p className="flex items-baseline gap-1">
        {value === null ? (
          <span className="text-lead text-ink-3">non disponible</span>
        ) : (
          <>
            <span className="text-display font-semibold tracking-tight text-ink">
              <AnimatedNumber value={value} format={format} />
            </span>
            {suffix && <span className="text-small text-ink-3">{suffix}</span>}
          </>
        )}
      </p>
      {hint && <div className="text-caption text-ink-2">{hint}</div>}
    </div>
  );
}
