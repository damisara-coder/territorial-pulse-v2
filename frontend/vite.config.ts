/// <reference types="vitest/config" />
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// En développement, le frontend appelle /api/... sur son propre serveur :
// Vite relaie ces requêtes vers l'API FastAPI (pas de problème de CORS).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");
  const apiTarget = env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8000";

  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      proxy: { "/api": { target: apiTarget, changeOrigin: true } },
    },
    preview: {
      port: 4173,
      proxy: { "/api": { target: apiTarget, changeOrigin: true } },
    },
    test: {
      environment: "node",
      include: ["src/**/*.test.ts"],
    },
  };
});
