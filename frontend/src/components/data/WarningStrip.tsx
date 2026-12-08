import { useDataStatus } from "../../context/DataStatusContext";

/**
 * Bandeau hachuré en haut de l'écran tant que des données fictives ou non déclarées
 * sont affichées : visible sur toute capture d'écran, même sans l'en-tête.
 */
export function WarningStrip() {
  const { nature } = useDataStatus();
  if (!nature?.showWarningStrip) return null;
  return <div aria-hidden="true" className="bg-hatch-fictive h-1.5 w-full" />;
}
