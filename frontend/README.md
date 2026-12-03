# Frontend — Territorial Pulse

**Périmètre :** Personne 3 · **Stack :** React 19, Vite, TypeScript (strict), Tailwind CSS 4, React Router 7.

L'interface **affiche** les données de la Personne 1 et les résultats de la Personne 2,
servis par l'API (`backend/`). Elle ne calcule aucun score, aucune tendance ni aucune
recommandation.

## Lancer

Prérequis : Node.js 20.19 ou plus récent, et l'API lancée (`cd backend && uvicorn main:app --reload`).

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173 — /api est relayé vers http://127.0.0.1:8000
```

| Script | Rôle |
|---|---|
| `npm run dev` | Serveur de développement avec relais `/api` vers FastAPI |
| `npm run build` | Vérification TypeScript puis build de production dans `dist/` |
| `npm run preview` | Sert le build (relais `/api` actif) |
| `npm run typecheck` | Vérification TypeScript seule |
| `npm test` | Tests unitaires (Vitest) |

Configuration : copier `.env.example` en `.env` si besoin (`VITE_API_PROXY_TARGET`,
`VITE_API_BASE_URL`).

## Structure

```
src/
├── main.tsx, App.tsx      # point d'entrée, routes
├── index.css              # design system : tokens Tailwind (@theme), base, utilitaires
├── types/contracts.ts     # types des réponses API — miroir des schémas Pydantic (test de parité côté backend)
├── services/
│   ├── apiClient.ts       # seul accès réseau : erreurs typées (HTTP, réseau, délai, réponse illisible)
│   └── endpoints.ts       # les 9 endpoints, sous forme de requêtes typées avec clé de cache
├── hooks/useApiQuery.ts   # états idle / loading / success / error, cache, annulation
├── context/               # état global des sources (GET /api/health) → badge et bandeau
├── lib/                   # logique pure testée : formatage, nature des données, catalogue d'affichage, erreurs
├── components/
│   ├── layout/            # AppShell, en-tête, navigation, en-tête de page
│   ├── ui/                # Panel, StatTile, Table, Badge, Button, Select, MissingValue, Skeleton
│   ├── states/            # LoadingState, ErrorState, EmptyState, AsyncContent
│   ├── data/              # badge de nature des données, bandeau, tendance, priorité, provenance
│   └── recommendations/   # RecommendationCard
├── pages/                 # Vue d'ensemble, Territoires, Comparer, Recommandations, Méthodologie, 404
├── charts/                # ScoreBar, ScoreBreakdown (barres 0–100 sans dépendance) ; Recharts pour les séries temporelles
└── maps/                  # (étape suivante) carte Leaflet / grille de remplacement
```

## Conventions

- **Aucun renommage des contrats** : les champs restent en snake_case, comme dans l'API.
- **Aucun calcul métier** : les scores, tendances, rangs et recommandations viennent de l'API.
- **Valeur manquante = « Non mesuré »**, jamais 0 (composant `MissingValue`).
- **Nature des données toujours visible** : badge dans l'en-tête et bandeau hachuré dès
  qu'une donnée fictive ou non déclarée est affichée. « Données réelles » n'apparaît que
  si les deux sources (indicateurs et analyses) déclarent `is_mock: false`.
- **Chaque requête passe par `AsyncContent`** : chargement, erreur avec « Réessayer »,
  absence de données, contenu.
- **Couleurs uniquement via les tokens** de `index.css` (la palette Tailwind par défaut est
  désactivée). Contrastes vérifiés : textes ≥ 4,5:1, bordures de contrôles ≥ 3:1.
- Libellés et précautions des indicateurs : `lib/indicatorCatalog.ts`, repris de
  `docs/api_contract.md` v0.3.0.
