import { useId, type SelectHTMLAttributes } from "react";

import { cn } from "../../lib/cn";

interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "id"> {
  label: string;
  options: Array<{ value: string; label: string }>;
  /** Libellé visible au-dessus du champ (sinon réservé aux lecteurs d'écran). */
  showLabel?: boolean;
}

/** Liste déroulante native : accessible au clavier et lisible sur mobile sans code supplémentaire. */
export function Select({ label, options, showLabel = true, className, ...props }: SelectProps) {
  const id = useId();
  return (
    <div className={cn("flex flex-col gap-1", className)}>
      <label htmlFor={id} className={showLabel ? "text-caption font-medium text-ink-2" : "sr-only"}>
        {label}
      </label>
      <select
        id={id}
        className="min-w-48 rounded-control border border-control bg-surface-2 px-3 py-1.5 text-small text-ink transition-colors hover:border-ink-3"
        {...props}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}
