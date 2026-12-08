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
├── index.css              # design system sombre : tokens Tailwind (@theme static), animations, hachures
├── types/contracts.ts     # types des réponses API — miroir des schémas Pydantic (test de parité côté backend)
├── services/
│   ├── apiClient.ts       # seul accès réseau : erreurs typées (HTTP, réseau, délai, réponse illisible)
│   └── endpoints.ts       # requêtes typées avec clé de cache, dont `panel(ids)` (tableaux de bord de tous les territoires)
├── hooks/                 # useApiQuery (états, cache, annulation), usePanel
├── context/               # sources (GET /api/health) ; sélection globale synchronisée avec l'URL (?t=, ?profil=)
├── lib/                   # logique pure testée : formatage, lecture des résultats du moteur (engine.ts),
│                          # rampes de couleur (colors.ts), exports CSV/PNG (export.ts), orientation GeoJSON (geo.ts)
├── components/
│   ├── layout/            # AppShell (barre latérale repliable, tiroir mobile), recherche globale, filtres globaux
│   ├── ui/                # Panel, KpiCard, AnimatedNumber, Icon, StatTile, Table, Badge, Button, Select, Skeleton…
│   ├── states/            # LoadingState, ErrorState, EmptyState, AsyncContent
│   ├── data/              # badge de nature des données, bandeau, tendance, priorité, provenance
│   ├── territory/         # FocusProfile (fiche condensée du territoire en focus)
│   └── recommendations/   # RecommendationCard
├── charts/                # ChartFrame (titre, légende, export), Tooltip, RankingChart, Heatmap, ScatterChart,
│                          # RadarChart, GroupedBars, WeightAllocation, ScoreBar, ScoreBreakdown
├── maps/                  # TerritoryMap (d3-geo + d3-zoom) et MapFallbackGrid (sans limites administratives)
└── pages/                 # Vue d'ensemble, Analyses, Comparer (studio), Décisions, Territoires, Méthodologie, 404
```

### Pages

| Route | Contenu | Endpoints |
|---|---|---|
| `/` | Indicateurs clés, exploration cartographique (carte, panneau du territoire masquable, plein écran, navigation précédent / suivant), classement animé | `/api/dashboard`, `/api/ranking`, `/api/analytics/summary`, `/api/geo/territories` |
| `/analyses` | Matrice territoires × composantes (ou × scénarios du crash-test), nuage de points à axes choisis | `/api/dashboard/{id}` pour chaque territoire, `/api/analytics/summary` |
| `/comparer?ids=` | Studio de 2 à 3 territoires : scores et intervalles de rang, écarts sur les composantes mesurées, forces et vigilance, exposition aux chocs (radar), composantes, indicateurs | `/api/compare`, `/api/analytics/summary` |
| `/crash-test?scenario=&t=` | Crash Test géopolitique : vue globale des risques, 7 scénarios (dont le favorable), comparateur à barres divergentes, matrices territoires × scénarios et × canaux, conséquences détaillées, carte à couches, résilience, canaux et calibration | `/api/analytics/summary` (`stress_test`), `/api/dashboard/{id}`, `/api/geo/territories`, `/api/ranking` |
| `/decisions` | Forces, fragilités, fiabilité, résilience, levier et recommandations par territoire | `/api/dashboard/{id}`, `/api/recommendations` |
| `/territoires/:id` | Fiche en sections (synthèse, composantes, forces et vigilance, recommandations, moteur, indicateurs) avec sommaire collant et navigation précédent / suivant (← →) | `/api/dashboard/{id}`, `/api/indicators/{id}`, `/api/recommendations/{id}`, `/api/ranking` |

`/recommandations` reste accessible et ouvre le centre de décision.

### Visualisations

Les graphiques sont dessinés en SVG par React ; les modules **d3** ne servent qu'aux
calculs (`d3-scale`, `d3-shape`, `d3-geo`, `d3-zoom`, `d3-selection`). Pas de bibliothèque
de graphiques complète : chaque graphique garde la typographie, les états et les tokens de
l'application. `html-to-image` est chargé à la demande pour l'export PNG ; les exports CSV
sont au format Excel français (`;`, virgule décimale, BOM UTF-8).

Règles suivies : aucune valeur manquante n'est tracée comme 0 (hachures « n.m. ») ; le
violet est réservé au territoire en focus ; les 4 profils du moteur sont distingués par la
forme (au-delà de 3 couleurs catégorielles, la lecture se dégrade) ; les intervalles de rang
et la part de l'indice réellement mesurée sont affichés à côté des scores. Une variable
n'est proposée sur un axe que si elle est mesurée pour au moins la moitié des territoires.

Le radar des composantes demande au moins 3 composantes mesurées ; avec les données
actuelles (2 sur 5), le studio affiche des barres groupées et l'explique. Le radar sert
pour l'exposition aux scénarios du crash-test, dont les valeurs ont une unité commune.
Les scénarios sans aucune perte calculée sont retirés et cités en note.

### Exploration, comparaison et présentation

- **Navigation entre territoires** (`components/territory/TerritorySwitcher.tsx`) : précédent,
  suivant (dans l'ordre du classement, en boucle) et sélection directe, au clavier avec ← →.
  Utilisée dans le panneau de la carte et sur la fiche territoire.
- **Lectures d'affichage** (`lib/insights.ts`, testé) : composante mesurée la plus haute et la
  plus basse, écarts entre territoires comparés, recouvrement des intervalles de rang, parcours
  de présentation. Rien n'est recalculé : on trie et on soustrait des valeurs du moteur ; une
  composante non mesurée n'est jamais comparée ni comptée comme zéro.
- **Mode présentation** (`context/Presentation.tsx`, bouton « Présenter » de l'en-tête) :
  interface épurée et parcours guidé construit à partir des données réelles (vue régionale,
  territoire en tête, territoire le plus fragile, fiche, comparaison, profils, décisions).
  ← → ou Espace pour naviguer, Échap pour quitter.
- **Animations** : entrée des pages et des cartes en CSS (`page-enter`, `animate-rise`,
  `bar-grow`, `lift`), zoom de la carte par `d3-transition`. Toutes sont neutralisées si le
  système demande moins d'animations (`index.css`, `lib/motion.ts`). La bibliothèque Motion
  n'est pas utilisée : elle n'a pas pu être installée ni vérifiée lors de cette étape. Les
  entrées de page sont centralisées dans `AppShell` (`page-enter`) pour pouvoir l'y brancher.

### Crash test géopolitique

Lecture du bloc `stress_test` du moteur (Personne 2), transmis tel quel par
`/api/analytics/summary` et typé dans `types/contracts.ts` (`StressTest`, `StressScenario`,
`StressScenarioRow`, `StressTerritory`, `StressChannel`, `StressCalibration`).

- `lib/stress.ts` (testé) : scénarios triés, territoires les plus touchés, résilience,
  conséquences d'un scénario pour un territoire (canal principal, exposition, indicateurs),
  statut de calibration (mesuré, proxy, hypothèse), indicateurs réellement touchés.
  Aucun score n'est recalculé.
- Le scénario favorable (`positive: true`, Nearshoring 2030) est affiché comme un **gain** ;
  il n'entre ni dans les pertes ni dans la résilience, comme dans le moteur. Une variation de 0
  est un résultat calculé (aucun choc ressenti), affichée en gris, jamais comme une absence.
- Couleurs : pertes en corail (`--color-loss-1..5`, rampe validée), gains en teal, exposition
  en violet ; hachures = hypothèse d'analyste.
- `lib/mapLayers.ts` (testé) : couches de la carte (Pulse Score, résilience, perte, gain,
  exposition à un canal), sélectionnées par `components/stress/MapLayerPicker.tsx`, sur la carte
  d'accueil comme sur la page Crash Test. Géométries et interactions inchangées.
- Composants : `charts/DivergingBars`, `charts/StressMatrix`, `charts/ExposureMatrix`,
  `charts/Resilience` (classement et quadrant des profils), `components/stress/StressParts`
  (avertissement, cartes de scénario, conséquences, canaux).
- Le crash-test apparaît aussi dans les fiches territoires (section « Crash test »), le Centre
  de décision (matrice des risques), la Méthodologie (méthode et calibration), l'Explorer, le
  Studio de comparaison et le mode présentation.

### Carte

`maps/TerritoryMap.tsx` dessine une carte choroplèthe des 8 territoires à partir de
`GET /api/geo/territories` (limites réelles) et de `/api/dashboard/{id}` (Pulse Score et
rang du moteur). Projection Mercator ajustée à la région (`d3-geo`), zoom et déplacement
(`d3-zoom`, transitions `d3-transition`).

- Couleur : rampe teal en 5 classes de 20 points, légende sous la carte ; territoire sans
  score hachuré.
- Survol ou focus clavier : liseré lumineux et infobulle (nom, profil, score, rang et
  intervalle de rang, couverture, recommandation prioritaire). Clic ou Espace : territoire en
  focus (`?t=`), le panneau voisin se met à jour et la carte zoome sur le territoire (commande
  « Suivre la sélection »). Double-clic ou Entrée : fiche du territoire.
- Légende interactive : survol d'une classe de score = mise en évidence, clic = verrouillage.
- Plein écran (API Fullscreen, sinon calque fixe) avec panneau du territoire masquable.
- Zoom : boutons +, −, réinitialiser ; Ctrl (ou ⌘) + molette ; deux doigts sur mobile.
  La molette seule et un doigt font défiler la page.
- Noms et scores à taille constante, placés sans chevauchement (`lib/labels.ts`, testé) : un
  territoire trop petit ou sans place reçoit une étiquette déportée avec un trait de rappel.
  Barre d'échelle calculée depuis la projection.
- Filtre global de profil : les territoires hors profil sont atténués.
- Provinces voisines hors région (si l'API les fournit) : repère grisé, sans données.

Les limites viennent de l'extraction geoBoundaries de la Personne 1 si elle existe
(`python -m data_pipeline.scripts.extract_boundaries`), sinon du fichier de référence
versionné `backend/reference/geo/tta_provinces.geojson` (OpenStreetMap, ODbL ; provenance
et contrôles dans `backend/reference/geo/README.md`). La source et la licence sont affichées
sous la carte. La grille classée (`MapFallbackGrid`) ne s'affiche que si aucun fichier
n'est lisible.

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
