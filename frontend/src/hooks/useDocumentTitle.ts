import { useEffect } from "react";

/** Titre de l'onglet : « <page> — Territorial Pulse ». */
export function useDocumentTitle(title: string | null | undefined): void {
  useEffect(() => {
    document.title = title ? `${title} — Territorial Pulse` : "Territorial Pulse";
  }, [title]);
}
