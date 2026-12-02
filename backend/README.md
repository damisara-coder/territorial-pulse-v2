# Backend — Territorial Pulse API

**Périmètre :** Personne 3 (selon le plan de réalisation ; voir `docs/integration_requests.md`, point E1).
**Stack :** Python 3.11+, FastAPI, Pydantic v2.

Le backend **expose et organise** les données de la Personne 1 et les résultats de la
Personne 2. Il ne calcule aucun score, aucune tendance, aucune recommandation.

## Structure

```
backend/
├── main.py                 # (étape 2) application FastAPI, CORS, erreurs → HTTP
├── core/
│   ├── config.py           # chemins des fichiers, CORS — variables d'environnement
│   └── errors.py           # exceptions métier, sans dépendance HTTP
├── api/
│   ├── routes/             # (étape 2) un fichier par ressource, HTTP uniquement
│   └── schemas/
│       ├── territory.py    # contrat A — données territoriales (Personne 1)
│       ├── analytics.py    # contrat B — résultats Analytics (Personne 2)
│       └── responses.py    # réponses de l'API, bloc meta, format d'erreur
├── services/
│   ├── json_source.py      # lecture JSON + cache + détection de la nature des données
│   ├── data_service.py     # accès aux données territoriales
│   └── analytics_service.py# adaptateur vers les résultats Analytics (seul point de branchement)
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
- que les types TypeScript du frontend restent alignés sur les schémas Pydantic.

## Lancement (à partir de l'étape 2)

```bash
cd backend
uvicorn main:app --reload --env-file .env    # .env optionnel, voir .env.example
```

Documentation interactive : <http://localhost:8000/docs>

## Basculer vers les vraies données

Dans `backend/.env` :

```
TERRITORIAL_DATA_PATH=data/processed/territorial_data.json
ANALYTICS_RESULTS_PATH=<fichier fourni par la Personne 2>
```

Aucun autre changement. Le badge « données fictives » disparaît seulement si le fichier
déclare `metadata.is_mock: false`.
