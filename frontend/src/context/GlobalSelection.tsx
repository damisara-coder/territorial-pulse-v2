/**
 * Filtres globaux partagés par toutes les vues, synchronisés avec l'URL :
 *   ?t=TNG-03        territoire en focus (violet sur tous les graphiques)
 *   ?profil=…        profil de territoire (typologie du moteur) pour filtrer les vues
 * L'URL reste partageable : un lien ouvre la même sélection.
 */

import { useCallback } from "react";
import { useSearchParams } from "react-router";

export interface GlobalSelection {
  focusId: string | null;
  profile: string | null;
  setFocus: (territoryId: string | null) => void;
  setProfile: (profile: string | null) => void;
  /** Ajoute les filtres globaux courants à un chemin interne. */
  withGlobals: (path: string) => string;
}

export function useGlobalSelection(): GlobalSelection {
  const [params, setParams] = useSearchParams();
  // `territoire` : ancien nom du paramètre, encore accepté pour les liens existants.
  const focusId = params.get("t") ?? params.get("territoire");
  const profile = params.get("profil");

  const update = useCallback(
    (key: "t" | "profil", value: string | null) => {
      const next = new URLSearchParams(params);
      next.delete("territoire");
      if (value) next.set(key, value);
      else next.delete(key);
      setParams(next);
    },
    [params, setParams],
  );

  const withGlobals = useCallback(
    (path: string) => {
      const [pathname, existing = ""] = path.split("?");
      const next = new URLSearchParams(existing);
      if (focusId && !next.has("t")) next.set("t", focusId);
      if (profile && !next.has("profil")) next.set("profil", profile);
      const search = next.toString();
      return search ? `${pathname}?${search}` : (pathname ?? path);
    },
    [focusId, profile],
  );

  return {
    focusId,
    profile,
    setFocus: (id) => update("t", id),
    setProfile: (value) => update("profil", value),
    withGlobals,
  };
}
