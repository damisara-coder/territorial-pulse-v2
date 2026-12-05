import type { ButtonHTMLAttributes } from "react";

import { cn } from "../../lib/cn";

type Variant = "primary" | "secondary" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary: "border-pulse-700 bg-pulse-700 text-on-strong hover:bg-pulse hover:border-pulse",
  secondary: "border-line-strong bg-surface-2 text-ink hover:border-control hover:bg-surface-3",
  ghost: "border-transparent bg-transparent text-pulse-strong hover:bg-pulse-wash",
};

export function Button({
  variant = "secondary",
  className,
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-control border px-3 py-1.5 text-small font-medium",
        "transition-colors duration-150 active:translate-y-px",
        "disabled:cursor-not-allowed disabled:opacity-50",
        VARIANTS[variant],
        className,
      )}
      {...props}
    />
  );
}
