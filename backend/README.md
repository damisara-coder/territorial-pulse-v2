# Backend — Territorial Pulse API

**Périmètre :** Personne 3 (selon le plan de réalisation ; voir `docs/integration_requests.md`, point E1).
**Stack :** Python 3.11+, FastAPI, Pydantic v2.

Le backend **expose et organise** les données de la Personne 1 et les résultats de la
Personne 2. Il ne calcule aucun score, aucune tendance, aucune recommandation.

## Structure

```
backend/
├── main.py                 # application FastAPI, CORS, Swagger, erreurs → HTTP
├── core/
│   ├── config.py           # chemins des fichiers, CORS — variables d'environnement
│   └── errors.py           # exceptions métier, sans dépendance HTTP
├── api/
│   ├── routes/             # un fichier par ressource, HTTP uniquement (+ common.py)
│   └── schemas/
│       ├── territory.py    # contrat A — données territoriales (Personne 1)
│       ├── analytics.py    # contrat B — résultats Analytics (Personne 2)
│       └── responses.py    # réponses de l'API, bloc meta, format d'erreur
├── services/
│   ├── json_source.py      # lecture JSON + cache + détection de la nature des données
│   ├── data_service.py     # accès aux données territoriales
│   ├── analytics_service.py# adaptateur vers les résultats Analytics (seul point de branchement)
│   ├── api_service.py      # assemble les réponses des endpoints (aucun calcul métier)
│   └── data_checks.py      # contrôles de cohérence non bloquants (années, clés)
├── fixtures/               # ⚠️ données FICTIVES de développement (voir fixtures/README.md)
├── docs/
│   ├── api_endpoints.md        # contrat de l'API (provisoire)
│   └── integration_requests.md # points à valider avec les Personnes 1 et 2
└── tests/                  # pytest
```

## Installation

```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate    —    macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
```

## Tests

```bash
cd backend
pytest
```

Les tests vérifient notamment :
- que les fixtures respectent les contrats et sont bien marquées fictives ;
- que les valeurs manquantes restent `null` ;
- que les doublons et fichiers non conformes sont refusés avec un message clair ;
- que la nature des données (`dev_fixture`, `mock`, `real`, `undeclared`) est bien détectée ;
- que les types TypeScript du frontend restent alignés sur les schémas Pydantic ;
- (`test_http_api.py`) les 9 endpoints via HTTP : réponses, codes d'erreur, format d'erreur unique,
  CORS et documentation Swagger. Ces tests sont ignorés si FastAPI n'est pas installé.

## Lancement

```bash
cd backend
uvicorn main:app --reload --env-file .env    # .env optionnel, voir .env.example
```

- Swagger : <http://localhost:8000/docs>
- ReDoc : <http://localhost:8000/redoc>
- Contrôle rapide : <http://localhost:8000/api/health>

## Données servies

Par défaut (`DATA_SOURCE=auto`), l'API sert les livrables réels dès qu'ils sont présents dans
le dépôt : `data/processed/territorial_data.json` (Personne 1) et `outputs/analytics.json`
(moteur de la Personne 2). Sinon, elle sert les fixtures fictives de `backend/fixtures/`.
`DATA_SOURCE=dev` force les fixtures ; voir `.env.example`.

Pour régénérer les résultats du moteur après une nouvelle livraison de données
(depuis la racine du dépôt) :

```bash
pip install -r analytics/requirements.txt
python -m analytics.pipeline.run --input data/processed/territorial_data.csv
```

La nature affichée (badge « Données réelles » ou « fictives ») vient des fichiers eux-mêmes :
`metadata.is_mock` pour les données, `meta.is_synthetic` pour les résultats du moteur.
