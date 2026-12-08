interface MissingValueProps {
  /** Pourquoi la valeur manque, si on le sait. */
  reason?: string;
}

/**
 * Valeur non mesurée. Jamais affichée comme zéro (contrat de données, règle 1) :
 * libellé explicite + soulignement pointillé, lisibles sans couleur.
 */
export function MissingValue({ reason }: MissingValueProps) {
  const explanation = reason ?? "Donnée non mesurée pour ce territoire. Ce n'est pas une valeur nulle.";
  return (
    <span className="underline-missing text-ink-3" title={explanation}>
      Non mesuré<span className="sr-only"> — {explanation}</span>
    </span>
  );
}
