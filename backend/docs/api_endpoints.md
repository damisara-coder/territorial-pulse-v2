# Contrat de l'API — Territorial Pulse (PROVISOIRE)

**Responsable :** Personne 3 · **Statut :** provisoire. Données territoriales alignées sur le contrat de la Personne 1
(`docs/api_contract.md` v0.3.0) ; résultats Analytics lus dans la sortie du moteur de la Personne 2
(`outputs/analytics.json`, produit par `python -m analytics.pipeline.run`)
et de la validation des points listés dans [`integration_requests.md`](integration_requests.md).

Ce document décrit ce que l'API **expose**. Il ne remplace pas le contrat de données de la
Personne 1 (`docs/api_contract.md`), qui reste la référence pour le format des données
territoriales. La documentation interactive Swagger sera disponible sur `/docs` une fois
le serveur lancé.

---

## 1. Principes

1. **Aucun calcul métier dans l'API.** Les données de la Personne 1 et les résultats de la
   Personne 2 sont servis tels quels. L'API trie, filtre et assemble, rien de plus.
2. **Objets imbriqués intacts.** `indicators`, `sources` et `analytics` sont repris sans
   renommage. Les champs supplémentaires ajoutés par les Personnes 1 ou 2 sont transmis.
3. **Valeurs manquantes explicites.** Une donnée indisponible vaut `null`. Elle n'est jamais
   remplacée, estimée ni empruntée à une autre année.
4. **Nature des données toujours visible.** Chaque réponse porte un bloc `meta`.
5. **Dégradation progressive.** Si l'Analytics est indisponible, les endpoints renvoient
   les indicateurs bruts avec `analytics: null` au lieu d'une erreur.

## 2. Bloc `meta` (présent dans chaque réponse sauf `/api/health`)

```json
"meta": {
  "territorial_data": {
    "available": true,
    "nature": "dev_fixture",
    "is_mock": true,
    "warning": "DONNÉES FICTIVES — NE PAS PUBLIER",
    "generated_at": "2026-12-02",
    "file": "backend/fixtures/dev_territorial_data.json",
    "error": null
  },
  "analytics": { "...": "même structure" },
  "period": "2024",
  "panel_size": 8
}
```

| `nature` | Signification | Affichage frontend |
|---|---|---|
| `dev_fixture` | Fixture fictive de la Personne 3 (`backend/fixtures/`) | Badge « Données fictives — développement » |
| `mock` | Données fictives de l'équipe (`data/mock/`) ou `is_mock: true` | Badge « Données fictives » |
| `real` | `is_mock: false` déclaré par le producteur | Sources et dates affichées |
| `undeclared` | `is_mock` absent | Badge « Nature des données non déclarée » — jamais présenté comme réel |

`panel_size` rappelle que le Pulse Score est **relatif au panel** de territoires.

## 3. Format d'erreur unique

```json
{ "error": { "code": "territory_not_found", "message": "Territoire inconnu : XXX-99.", "details": { "territory_id": "XXX-99" } } }
```

| HTTP | `code` | Cas |
|---|---|---|
| 404 | `territory_not_found` | Un ou plusieurs `territory_id` inconnus (`details.unknown_ids` pour `/compare`) |
| 404 | `year_not_available` | Année absente pour ce territoire (`details.years_available`) |
| 422 | `validation_error` | Paramètre invalide (ex. `ids` avec moins de 2 ou plus de 5 éléments) |
| 503 | `data_source_unavailable` | Fichier de données territoriales introuvable |
| 503 | `invalid_data_file` | Fichier présent mais non conforme au contrat (`details` indique quoi) |
| 404 | `not_found` *(ajouté à l'étape 2)* | Route inexistante |
| 4xx | `http_error` *(ajouté à l'étape 2)* | Autre erreur HTTP du framework (ex. 405 méthode non autorisée) |
| 500 | `internal_error` | Erreur inattendue. Le détail technique n'est jamais exposé, il est journalisé côté serveur |

Pour les erreurs `validation_error` produites par FastAPI (type ou bornes d'un paramètre),
`details.errors` liste les paramètres fautifs (`type`, `loc`, `msg`, `input`).

## 4. Endpoints

| Méthode et chemin | Paramètres | Réponse | Erreurs |
|---|---|---|---|
| `GET /api/health` *(ajouté)* | — | `status` (`ok` / `degraded`), état des deux sources, `issues` | — |
| `GET /api/regions` | — | `items: [{region, territory_count}]`, `meta` | 503 |
| `GET /api/territories` | `region?: str`, `year?: int` | `items: [{territory_id, region, territory_name, years_available, latest_year}]`, `meta` | 503 |
| `GET /api/dashboard/{territory_id}` | `year?: int` (défaut : la plus récente) | `territory`, `indicators`, `sources`, `indicator_years`, `analytics \| null`, `rank \| null`, `meta` | 404, 503 |
| `GET /api/indicators/{territory_id}` | — | `territory`, `history: [enregistrements du contrat A]` (années croissantes), `meta` | 404, 503 |
| `GET /api/ranking` | `region?: str`, `year?: int`, `limit?: int (1–100)` | `year`, `total`, `method`, `items: [{position, territory_id, territory_name, region, pulse_score, trend}]`, `unranked`, `meta` | 422, 503 |
| `GET /api/compare` | `ids: str` (2 à 5 ids séparés par des virgules), `year?: int` | `year`, `territories: [{territory, indicators, sources, indicator_years, analytics}]`, `meta` | 404, 422, 503 |
| `GET /api/recommendations/{territory_id}` | — | `territory`, `pulse_score`, `recommendations`, `meta` | 404, 503 |
| `GET /api/analytics/summary` *(ajouté)* | — | `available`, `engine_meta`, `methodology`, `region_summary`, `typology`, `stress_test` (blocs du moteur transmis tels quels), `meta` | 503 |
| `GET /api/recommendations` *(ajouté)* | `region?: str`, `priority?: str` | `items: [{territory, pulse_score, recommendations}]`, `meta` | 503 |
| `GET /api/geo/territories` *(ajouté)* | — | `available`, `file`, `origin` (`pipeline` / `reference`), `source`, `geojson` (FeatureCollection, `properties.territory_id`), `context` (provinces voisines ou `null`), `unmatched_territory_ids`, `reason`, `meta` | 503 (fichier de limites illisible) |

### Règles particulières

- **Classement (`/ranking`, `rank`)** : `method: "analytics_rank"` quand le moteur fournit un
  `rank` pour chaque territoire classé : ce rang et son intervalle (`rank_interval`, rangs
  possibles selon la sensibilité aux poids) sont repris tels quels. À défaut (fixture de
  développement, panel filtré), `method: "pulse_score_order"` : tri décroissant du
  `pulse_score` fourni. Ce n'est pas un calcul. Les
  territoires sans `pulse_score` sont listés dans `unranked`, jamais classés derniers.
  En cas d'égalité, les territoires partagent le même rang (1, 2, 2, 4), pour ne pas les
  départager arbitrairement. `total` compte tous les territoires classés, même avec `limit`.
  Le `rank` du dashboard est calculé sur tout le panel de l'année, toutes régions confondues.
  Si la Personne 2 fournit son propre classement, il remplacera ce tri.
- **Année des résultats Analytics** : celle déclarée par le moteur (`meta.latest_period`,
  « 2024 » ou « 2024-06 ») ; à défaut, la dernière année des données territoriales. Pour une
  autre année, `analytics` vaut `null`. Un écart d'année ou de version des données
  (`data_quality.dataset_version`) entre le moteur et les données servies est signalé par
  `/api/health`.
- **Résultats du moteur** : chaque résultat par territoire est servi tel quel dans `analytics`,
  y compris les champs propres au moteur (`coverage`, `reliable`, `rank`, `rank_interval`,
  `typology`, `narrative`, et dans les recommandations `id`, `rule`, `evidence`,
  `disclaimer`). La nature (`real` / `mock`) vient de `meta.is_synthetic`.
- **Données territoriales (contrat v0.3.0)** : lues sous la clé `territories`. `territory.admin_code`
  et `indicator_years` sont copiés tels quels, sans conversion de type. `indicator_years[k]` donne
  l'année réelle de la valeur `k`, qui peut être antérieure à `territory.year` (ex. nuitées 2019 pour
  le millésime 2024) : le frontend l'affiche alors à côté de la valeur. S'il est absent du fichier
  source, il vaut `{}` (millésime inconnu, jamais remplacé par `year`).
- **Contrôles de cohérence** : `/api/health` signale dans `issues`, sans rien rejeter ni modifier,
  les écarts aux règles §3.2 du contrat (clés différentes, source ou année pour une valeur non
  mesurée, valeur mesurée sans année, année postérieure à l'année de référence).
- **Limites administratives (`/geo/territories`)** : `BOUNDARIES_PATH` s'il est défini ; sinon le
  fichier produit par le script de la Personne 1 (`python -m data_pipeline.scripts.extract_boundaries`),
  le plus récent de `data/raw/GEOBOUNDARIES-MAR-ADM2__limites-provinces__*.geojson`
  (`origin: "pipeline"`) ; sinon le fichier versionné `backend/reference/geo/tta_provinces.geojson`
  (OpenStreetMap, ODbL, `origin: "reference"`, voir `backend/reference/geo/README.md`).
  Géométries transmises sans modification ; le bloc `metadata` du fichier (source, licence,
  attribution, contrôles) est servi dans `source`. `context` contient les provinces voisines
  quand le fichier les fournit. Si aucun fichier n'est lisible : `available: false`,
  `geojson: null` et `reason` (le frontend affiche alors une grille). `unmatched_territory_ids`
  liste les territoires servis sans géométrie.
- **Recommandations** : servies telles quelles. Les champs `signal` et `evidence`, s'ils
  sont ajoutés par la Personne 2, seront transmis sans modification.

## 5. Exemple — `GET /api/dashboard/TNG-01`

```json
{
  "territory": { "territory_id": "TNG-01", "region": "Tanger-Tétouan-Al Hoceïma", "territory_name": "Tanger-Assilah", "admin_code": null, "year": 2024 },
  "indicators": { "population": 1068000, "unemployment_rate": 11.4, "establishment_count": 14900, "tourism_activity": 1610000, "night_lights": 39.5 },
  "sources": { "population": "MOCK", "unemployment_rate": "MOCK", "establishment_count": "MOCK", "tourism_activity": "MOCK", "night_lights": "MOCK" },
  "indicator_years": { "population": 2024, "unemployment_rate": 2024, "establishment_count": 2024, "tourism_activity": 2024, "night_lights": 2024 },
  "analytics": {
    "territory_id": "TNG-01",
    "pulse_score": 81,
    "scores": { "employment": 66, "business": 92, "tourism": 95, "night_lights": 100 },
    "trend": { "direction": "improving", "variation": 3.5 },
    "recommendations": [ { "title": "…", "priority": "medium", "reason": "…", "actions": ["…"] } ]
  },
  "rank": { "position": 1, "total": 8, "method": "pulse_score_order" },
  "meta": { "...": "voir section 2" }
}
```

*Toutes les valeurs de cet exemple viennent des fixtures fictives.*

## 6. Configuration

| Variable | Défaut | Rôle |
|---|---|---|
| `DATA_SOURCE` | `auto` | `auto` : livrables réels si `data/processed/territorial_data.json` ET `outputs/analytics.json` existent, sinon fixtures ; `real` ; `dev` |
| `TERRITORIAL_DATA_PATH` | selon `DATA_SOURCE` | Données territoriales (prime sur `DATA_SOURCE`) |
| `ANALYTICS_RESULTS_PATH` | selon `DATA_SOURCE` | Résultats Analytics (prime sur `DATA_SOURCE`) |
| `BOUNDARIES_PATH` | extraction de la Personne 1, sinon `backend/reference/geo/tta_provinces.geojson` | Limites administratives pour la carte |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Origines autorisées (frontend Vite) |

Les données et les résultats sont choisis ensemble pour ne pas mélanger sans le vouloir des
indicateurs réels et des analyses fictives.
