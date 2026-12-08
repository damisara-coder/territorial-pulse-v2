# Territorial Pulse

**Baromètre de l'économie territoriale au Maroc — Région Tanger-Tétouan-Al Hoceïma (8 préfectures et provinces).**

Territorial Pulse croise des statistiques publiques officielles (HCP, Observatoire du Tourisme) avec un signal satellitaire d'activité nocturne (NASA/NOAA VIIRS via Google Earth Engine) pour produire un jeu de données territorial traçable, un indice composite (TPI), une typologie des provinces, un simulateur de chocs géopolitiques et une interface cartographique interactive.

> **Principe directeur :** aucune valeur n'est inventée ou interpolée en silence. Chaque chiffre publié est traçable jusqu'à son fichier source, son URL, sa date et son empreinte SHA-256 ; toute donnée introuvable reste vide et documentée.

---

## Architecture du projet

```
territorial-pulse-v2/
├── data/
│   ├── raw/                  # Fiches de provenance (.provenance.json) et journal des téléchargements
│   ├── processed/            # Livrables réels (CSV, JSON, Excel, rapport qualité, catalogue)
│   └── mock/                 # Données fictives de démonstration (strictement séparées)
├── data_pipeline/            # Pipeline ETL reproductible, agrégation zonale, contrôles qualité & export Excel
├── analytics/                # Moteur d'analyse (TPI, typologie K-Means, crash-test, optimisation budgétaire)
├── outputs/                  # Sorties JSON précalculées consommées par l'API
├── backend/                  # API REST FastAPI + Pydantic v2 + limites géographiques de référence
├── frontend/                 # Application web React 19 + TypeScript + Vite + Tailwind + D3
└── docs/                     # Contrat de données, registre des sources et rapport méthodologique
```

---

## Données réelles & Couverture

Périmètre : **8 territoires** (`TNG-01` à `TNG-08`), année de référence **2024**.
Taux de remplissage actuel : **33 cellules sur 40 (82,5 %)**, **8/8 contrôles qualité automatiques réussis (`C01`–`C08`)**.

### 1. Jeu principal (`data/processed/territorial_data.*`)

| Indicateur | Source | Couverture | Millésime | Contrôle régional |
|---|---|---|---|---|
| `unemployment_rate` — Taux de chômage | `HCP-RGPH-2024-ACT` | **8/8 (100 %)** | 2024 | Encadré (`15,3 %` ≤ `19,6 %` ≤ `29,6 %`) |
| `population` — Population municipale | `HCP-RGPH-2024-POP` | **8/8 (100 %)** | 2024 | Somme exacte (`4 008 655 = 4 008 655`) |
| `establishment_count` — Établissements à but lucratif | `HCP-CEE-2024` | **8/8 (100 %)** | 2024 | Somme exacte (`124 653 = 124 653`) |
| `night_lights` — Radiance nocturne moyenne (VIIRS) | `VIIRS-GEE-V22` | **8/8 (100 %)** | 2023 | Calcul zonal GEE (`94 604` pixels) |
| `tourism_activity` — Nuitées (EHTC classés) | `OBS-TOUR-MANUEL` | **1/8 (12,5 %)** | 2024 | Tanger-Assilah (`1 772 044`, TDB p. 7) |

### 2. Jeu d'expositions géopolitiques (`data/processed/exposure_data.*`)

Alimente le module de **crash-test géopolitique** (`8/8` territoires, 2024, `HCP-CEE-2024`) :
* `industrial_employment_share` & `large_establishment_employment_share` (établissements de 200+ salariés) pour calibrer le canal **Demande européenne** (ex. Fahs-Anjra : `85,1 %` industriel / `80,3 %` en 200+ salariés ; Tanger-Assilah : `54,2 %` / `40,0 %`).
* Somme de l'emploi permanent des 8 provinces : **`501 547`** (écart `0` avec le total régional HCP).

### Précautions d'interprétation

* **Chômage RGPH ≠ EMO :** les taux proviennent du recensement RGPH 2024 (descendant à la province), et non de l'enquête trimestrielle EMO (BIT, nationale/régionale).
* **Population municipale ≠ population légale :** le jeu retient uniformément la population municipale (`4 008 655` dans la région).
* **VIIRS (`night_lights`) :** signal indirect (moyenne par unité de surface en 2023). La moyenne corrèle à `+0,45` avec la population, tandis que la masse lumineuse totale (`moyenne × pixels`) corrèle à `+0,88`.
* **Tourisme (`tourism_activity`) :** couvre uniquement les établissements classés (EHTC) et exclut les destinations à cheval sur plusieurs provinces (ex. Tamuda Bay). Une case vide signifie *non mesuré*, jamais *zéro*.

---

## Livrables Data & Documentation

| Fichier | Description |
|---|---|
| [`data/processed/territorial_pulse_jeu_de_donnees.xlsx`](data/processed/territorial_pulse_jeu_de_donnees.xlsx) | **Jeu de données consolidé Excel** (8 onglets : vue d'ensemble KPI, données territoriales, expositions, détails pixels VIIRS & ratios, référentiel, dictionnaire, provenance SHA-256 et contrôle qualité) |
| [`data/processed/territorial_data.csv`](data/processed/territorial_data.csv) / [`.json`](data/processed/territorial_data.json) | Jeu principal conforme au contrat (20 colonnes) |
| [`data/processed/exposure_data.csv`](data/processed/exposure_data.csv) / [`.json`](data/processed/exposure_data.json) | Expositions sectorielles pour le crash-test |
| [`data/processed/data_quality_report.json`](data/processed/data_quality_report.json) | Couverture, manquants, contrôles `C01`–`C08`, cohérence et `display_guidance` |
| [`data/processed/sources_catalog.json`](data/processed/sources_catalog.json) | Résolution `source_id` → URL, période, licence et empreinte |
| [`docs/api_contract.md`](docs/api_contract.md) | Contrat de données v0.3.0 et dictionnaire des champs |
| [`docs/data_sources.md`](docs/data_sources.md) | Registre complet des sources retenues et écartées |
| [`docs/rapport_data_engineering.md`](docs/rapport_data_engineering.md) | Rapport technique détaillé du pipeline de données |

---

## Moteur analytique & Application

* **Indice Territorial Pulse (TPI) :** agrégation normalisée des composantes mesurées (`emploi`, `dynamisme entrepreneurial`, `luminosité nocturne`), accompagnée d'une analyse de sensibilité des poids (corrélation de Spearman et intervalle de rang par province).
* **Typologie & Aide à la décision :** clustering K-Means des profils territoriaux, système expert à règles explicites avec preuves chiffrées, optimiseur de budget (frontière efficacité ↔ équité) et simulateur de chocs géopolitiques (7 scénarios).
* **API & Carte interactive :** backend FastAPI exposant les endpoints `/api/*` + frontend React/TypeScript avec carte choroplèthe des 8 provinces ([`backend/reference/geo/tta_provinces.geojson`](backend/reference/geo/tta_provinces.geojson)), comparateur multi-provinces et fiches territoriales.
* **Séries temporelles :** les modules nécessitant un historique mensuel (nowcasting du chômage, explications SHAP et détection d'anomalies) sont désactivés sur la photographie annuelle réelle et démontrés séparément sur `data/mock/`.

---

## Démarrage rapide

### 1. Pipeline de données & Export Excel

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate  |  macOS / Linux : source .venv/bin/activate
pip install -r data_pipeline/requirements.txt

# Extraction complète, transformation et contrôle qualité (exit 0 si C01–C08 passent)
python -m data_pipeline.scripts.run_pipeline

# Rejouer en local sans requête réseau à partir de data/raw/
python -m data_pipeline.scripts.run_pipeline --sans-reseau

# Générer / mettre à jour le classeur Excel consolidé
python -m data_pipeline.scripts.export_excel
```

### 2. Moteur d'analyse

```bash
pip install -r analytics/requirements.txt
python -m analytics.pipeline.run --input data/processed/territorial_data.csv
```

### 3. API Backend & Interface Frontend

```bash
# Terminal 1 — API FastAPI (http://127.0.0.1:8000)
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# Terminal 2 — Frontend React (http://localhost:5173)
cd frontend
npm install
npm run dev
```

### 4. Tests

```bash
# Pipeline de données
python -m data_pipeline.tests.test_export_excel
python -m data_pipeline.tests.test_tourism_manuel
python -m data_pipeline.tests.test_viirs_gee
python -m data_pipeline.tests.test_geo
python -m data_pipeline.tests.test_viirs

# Analytics, Backend & Frontend
pytest analytics/tests
cd backend && pytest
cd frontend && npm test
```

---

## Règles de gouvernance des données

1. **Aucune valeur inventée :** une donnée absente reste vide (`null` / `NaN`), jamais `0`.
2. **Traçabilité intégrale :** chaque valeur non nulle porte son `source_id`, son millésime et une fiche de provenance SHA-256.
3. **Accès respectueux des sources :** respect de `robots.txt`, temporisation entre requêtes, cache local, et aucun contournement d'authentification.
4. **Séparation stricte réel / fictif :** aucune donnée de `data/mock/` ne figure dans `data/processed/` ni dans les livrables réels.
