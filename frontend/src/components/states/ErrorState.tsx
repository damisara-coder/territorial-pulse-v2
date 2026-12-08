import { presentError } from "../../lib/errorMessages";
import { Button } from "../ui/Button";

interface ErrorStateProps {
  error: unknown;
  onRetry?: () => void;
  /** Version compacte, pour une erreur de rafraîchissement au-dessus de données déjà affichées. */
  compact?: boolean;
}

/** Erreur : ce qui s'est passé, comment y remédier, et le détail technique en second plan. */
export function ErrorState({ error, onRetry, compact = false }: ErrorStateProps) {
  const { title, message, retryable, technical } = presentError(error);
  const retry = retryable && onRetry && (
    <Button variant="secondary" onClick={onRetry}>
      Réessayer
    </Button>
  );

  if (compact) {
    return (
      <div role="alert" className="mb-4 flex flex-wrap items-center gap-3 rounded-control border border-critical/40 bg-critical-wash px-3 py-2 text-small">
        <span className="font-medium text-critical-text">{title}.</span>
        <span className="text-ink-2">Les données affichées peuvent ne pas être à jour.</span>
        {retry}
      </div>
    );
  }

  return (
    <div role="alert" className="flex flex-col items-start gap-3 rounded-panel border border-critical/40 bg-critical-wash p-5">
      <div>
        <p className="font-semibold text-critical-text">{title}</p>
        <p className="mt-1 max-w-[68ch] text-small text-ink">{message}</p>
      </div>
      {retry}
      <details className="text-caption text-ink-3">
        <summary className="cursor-pointer">Détail technique</summary>
        <p className="mt-1 font-normal break-words">{technical}</p>
      </details>
    </div>
  );
}
