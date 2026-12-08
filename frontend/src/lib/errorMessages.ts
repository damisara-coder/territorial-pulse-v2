/**
 * Traduit une erreur technique en message utile pour un décideur.
 * Le détail technique reste disponible, mais en second plan.
 */

import { ApiError } from "../services/apiClient";

export interface ErrorPresentation {
  title: string;
  message: string;
  /** Réessayer peut-il résoudre le problème ? */
  retryable: boolean;
  /** Détail pour l'équipe technique (code, statut). */
  technical: string;
}

const BY_CODE: Record<string, { title: string; message: string; retryable: boolean }> = {
  territory_not_found: {
    title: "Territoire introuvable",
    message: "Ce territoire n'existe pas dans les données chargées. Choisissez-en un dans la liste.",
    retryable: false,
  },
  year_not_available: {
    title: "Année non disponible",
    message: "Les données de ce territoire ne couvrent pas l'année demandée.",
    retryable: false,
  },
  validation_error: {
    title: "Sélection invalide",
    message: "La sélection demandée n'est pas valide. Modifiez-la puis relancez l'affichage.",
    retryable: false,
  },
  data_source_unavailable: {
    title: "Données territoriales introuvables",
    message: "Le serveur ne trouve pas le fichier de données. Vérifiez la configuration du backend (TERRITORIAL_DATA_PATH).",
    retryable: true,
  },
  invalid_data_file: {
    title: "Données non conformes",
    message: "Le fichier de données ne correspond pas au format attendu par le serveur. Le détail technique indique l'écart.",
    retryable: true,
  },
  not_found: {
    title: "Ressource introuvable",
    message: "L'adresse demandée n'existe pas dans l'API.",
    retryable: false,
  },
  internal_error: {
    title: "Erreur du serveur",
    message: "Le serveur a rencontré une erreur inattendue. Réessayez dans un instant.",
    retryable: true,
  },
  network: {
    title: "Serveur injoignable",
    message: "L'API ne répond pas. Vérifiez qu'elle est lancée (uvicorn main:app), puis réessayez.",
    retryable: true,
  },
  timeout: {
    title: "Délai dépassé",
    message: "Le serveur met trop de temps à répondre. Réessayez dans un instant.",
    retryable: true,
  },
  invalid_response: {
    title: "Réponse illisible",
    message: "Le serveur a renvoyé une réponse inattendue. Vérifiez que l'adresse de l'API est correcte.",
    retryable: true,
  },
};

export function presentError(error: unknown): ErrorPresentation {
  if (error instanceof ApiError) {
    const known = BY_CODE[error.code] ?? BY_CODE[error.kind];
    const technical = [error.status !== null ? `HTTP ${error.status}` : null, error.code, error.message]
      .filter(Boolean)
      .join(" — ");
    if (known) {
      let message = known.message;
      const years = error.details["years_available"];
      if (error.code === "year_not_available" && Array.isArray(years) && years.length > 0) {
        message = `${message} Années disponibles : ${years.join(", ")}.`;
      }
      const unknownIds = error.details["unknown_ids"];
      if (error.code === "territory_not_found" && Array.isArray(unknownIds) && unknownIds.length > 0) {
        message = `Territoire(s) inconnu(s) : ${unknownIds.join(", ")}. Choisissez des territoires dans la liste.`;
      }
      return { ...known, message, technical };
    }
    return {
      title: "Erreur",
      message: error.message,
      retryable: (error.status ?? 500) >= 500,
      technical,
    };
  }
  return {
    title: "Erreur inattendue",
    message: "Une erreur inattendue est survenue dans l'interface.",
    retryable: true,
    technical: error instanceof Error ? error.message : String(error),
  };
}
