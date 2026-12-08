/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL de base de l'API. Vide = même origine (relais Vite en développement). */
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_API_PROXY_TARGET?: string;
}
