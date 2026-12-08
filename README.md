# Territorial Pulse

**Baromètre de l'économie territoriale au Maroc.**

Projet de fin d'études — LSI, Faculté des Sciences et Techniques de Tanger.
MVP centré sur la région **Tanger-Tétouan-Al Hoceïma** (8 préfectures et provinces).

---

## Objectif

Produire, à partir de **sources publiques réelles**, un jeu de données territorial
annuel traçable et contrôlé qualité, exposé par une API et visualisé dans une interface
cartographique.

L'objectif technique du périmètre data est volontairement austère : **ne jamais publier
une valeur dont on ne peut pas dire d'où elle vient**. Une donnée manquante assumée vaut
mieux qu'une estimation silencieuse.

---

## Équipe et périmètres

| Personne | Périmètre | Dossiers |
|---|---|---|
| **Personne 1** — Data Engineering | Collecte, nettoyage, contrôle qualité, contrat de données | `data/`, `data_pipeline/`, `docs/` |
| **Personne 2** — Backend / API | Exposition des données produites | `backend/` |
| **Personne 3** — Frontend / Analytics | Visualisation, analyses | `frontend/`, `analytics/` |

Les dossiers `frontend/`, `backend/` et `analytics/` sont créés **vides** (un `.gitkeep`
pour que Git les suive) et appartiennent à leurs propriétaires respectifs.

---

## Structure du dépôt

```
territorial-pulse-v2/
├── data/
│   ├── raw/          # Fichiers sources tels que téléchargés — NON versionné (volumineux)
│   ├── processed/     # Livrables du pipeline — versionné
│   └── mock/          # Données FICTIVES de test — versionné, clairement marqué
├── data_pipeline/
│   └── scripts/       # Scripts d'extraction, transformation, contrôle qualité
├── backend/           # Personne 2
├── frontend/          # Personne 3
├── analytics/         # Personne 3
├── docs/
│   ├── api_contract.md    # ⭐ Contrat de données — à lire en premier
│   └── data_sources.md    # Registre de traçabilité des sources
├── .env.example       # Variables d'environnement attendues (sans valeurs)
├── .gitignore
└── README.md
```

---

## Livrables du pipeline

| Fichier | Contenu |
|---|---|
| `data/processed/territorial_data.csv` | Version aplatie, une ligne par (territoire, année) |
| `data/processed/territorial_data.json` | Version structurée, avec métadonnées |
| `data/processed/data_quality_report.json` | Couverture, manquants, doublons, valeurs aberrantes |
| `data/processed/sources_catalog.json` | Résolution `source_id` → URL, date, période, niveau géo. |
| `data/processed/exposure_data.csv` / `.json` | Expositions aux chocs extérieurs, pour le crash-test. **Fichiers séparés**, sans effet sur le contrat principal. |

Le format exact de chacun est figé dans **[`docs/api_contract.md`](docs/api_contract.md)**.

---

## Pour mes coéquipières — comment vous brancher

1. Lisez **[`docs/api_contract.md`](docs/api_contract.md)**. C'est la seule source de
   vérité sur le format.
2. Développez dès maintenant contre `data/mock/`, qui respecte le contrat à 100 %.
3. Quand les données réelles arrivent dans `data/processed/`, vous ne changez **qu'un
   chemin de fichier**. Aucune autre adaptation.
4. Si vous avez besoin d'un champ qui n'existe pas dans le contrat : demandez-le, ne le
   créez pas de votre côté.

> ⚠️ **Tout ce qui se trouve dans `data/mock/` est fictif** et ne doit jamais être
> présenté comme un résultat. Ces fichiers portent `"is_mock": true` dans leurs
> métadonnées.

---

## Indicateurs du MVP

5 indicateurs, plafond fixé à 6.

| Indicateur | Nature |
|---|---|
| Taux de chômage | Statistique officielle |
| Population | Statistique officielle |
| Nombre d'établissements économiques | Statistique officielle |
| Activité touristique (nuitées) | Statistique officielle |
| Radiance nocturne (VIIRS) | **Source alternative** — signal indirect |

Les limites d'interprétation de la source alternative sont écrites dans
[`docs/api_contract.md`](docs/api_contract.md), section 2.1. Elles sont à reprendre
telles quelles dans l'interface : un indicateur satellite présenté sans réserve est
trompeur.

---

## Règles de travail sur les données

Ces règles ne sont pas négociables et s'appliquent à tout code du périmètre data.

1. **Aucune valeur inventée.** Donnée introuvable → champ vide (`NaN`), lacune documentée.
2. **Toute valeur est traçable** : source, URL, date de téléchargement, période, niveau
   géographique, fichier d'origine.
3. **Aucun contournement de protection.** Si un site bloque le téléchargement
   automatique, le pipeline demande un dépôt manuel dans `data/raw/`.
4. **Pas de scraping agressif** : délais entre requêtes, cache local, `robots.txt`
   respecté, conditions d'utilisation consignées.
5. **Aucune suppression silencieuse.** Doublons, manquants et valeurs aberrantes sont
   signalés dans `data_quality_report.json`.
6. **Aucun secret ni gros fichier brut dans Git.** `.env` et `.gitignore`.
7. **Les données de test restent dans `data/mock/`**, clairement marquées fictives.
8. **Les données alternatives sont des signaux indirects.** Leurs limites sont écrites,
   pas sous-entendues.

---

## Branches

| Branche | Rôle |
|---|---|
| `main` | Stable. Rien n'y est poussé directement. |
| `dev` | Intégration des trois périmètres. |
| `feature/data-pipeline` | Travail de la Personne 1. |

Flux : `feature/*` → `dev` → `main`.

---

## Mise en route (périmètre data)

```bash
git clone https://github.com/damisara-coder/territorial-pulse-v2.git
cd territorial-pulse-v2
git checkout feature/data-pipeline

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

cp .env.example .env   # puis remplir les valeurs localement
pip install -r data_pipeline/requirements.txt
```

### Lancer le pipeline

```bash
# Tout : téléchargement, transformation, contrôle qualité
python -m data_pipeline.scripts.run_pipeline

# Rejouer sans toucher au réseau, à partir de data/raw/
python -m data_pipeline.scripts.run_pipeline --sans-reseau

# Régénérer les données fictives de data/mock/
python -m data_pipeline.scripts.make_mock

# Reprendre un export Earth Engine déposé dans data/raw/
python -m data_pipeline.scripts.extract_viirs_gee

# Vérifier un composite VIIRS local, sans rien calculer (voie alternative)
python -m data_pipeline.scripts.extract_viirs --verifier

# Tests
python -m data_pipeline.tests.test_geo
python -m data_pipeline.tests.test_viirs
python -m data_pipeline.tests.test_viirs_gee
```

Le code de sortie vaut `0` si les huit contrôles qualité passent, `1` sinon — utilisable
tel quel dans une intégration continue.

Les étapes peuvent aussi se lancer séparément : `extract_rgph`, `transform`,
`quality_report`.

### Ce que fait le pipeline

| Module | Rôle |
|---|---|
| `config.py` | Toutes les constantes : territoires, indicateurs, catalogue de sources. Aucune chaîne « magique » ailleurs. |
| `fetcher.py` | Client HTTP poli : délai entre requêtes, cache local, empreintes SHA-256, arrêt net si un site demande une authentification. |
| `scripts/extract_rgph.py` | Télécharge les données du portail RGPH et les dépose dans `data/raw/` avec leur fiche de provenance. |
| `scripts/extract_boundaries.py` | Récupère les limites administratives des 8 provinces (geoBoundaries, ODbL). |
| `scripts/extract_tourism.py` | Nuitées par destination depuis data.gov.ma (ODbL). |
| `scripts/extract_exposure.py` | Expositions aux chocs extérieurs (crash-test), fichier séparé. |
| `earthengine/viirs_zonal.js` | Script Earth Engine autonome : les 8 polygones sont dedans, rien à téléverser. |
| `scripts/extract_viirs_gee.py` | Reprend l'export Earth Engine et le met au format du pipeline. |
| `scripts/extract_viirs.py` | Voie locale, conservée : agrège un composite GeoTIFF si tu en obtiens un. |
| `geo.py` | Lecture de GeoTIFF par fenêtre et agrégation zonale, sans `rasterio` ni GDAL. |
| `tests/test_geo.py` | Tests de l'agrégation zonale sur rasters synthétiques. |
| `tests/test_viirs.py` | Test de bout en bout de l'étape VIIRS, raster compressé inclus. |
| `scripts/transform.py` | Construit le CSV et le JSON conformes au contrat. Rapproche les noms par clé normalisée. |
| `scripts/quality_report.py` | Couverture, manquants, doublons, aberrantes, 8 contrôles, additivité provinces/région. |
| `scripts/make_mock.py` | Génère les données fictives de `data/mock/`. |

---

## État d'avancement

- [x] **Étape 0bis** — dépôt initialisé, structure, contrat de données, registre de sources
- [x] **Étape 1** — sources vérifiées le 2026-11-30 — 3 indicateurs sur 5 sécurisés au
      niveau provincial. 3 décisions en attente, voir `docs/api_contract.md` section 8
- [x] **Étape 2** — extraction, cache local, dépôt tracé dans `data/raw/`
- [x] **Étape 3** — transformation vers le contrat de données
- [x] **Étape 4** — contrôle qualité et `data_quality_report.json`
- [x] **Étape 5** — `unemployment_rate` débloqué par extraction filtrée
- [x] **Étape 6** — VIIRS : **intégré le 2026-12-08, 8 territoires sur 8**, via Google
      Earth Engine. La décision Q5 du 2026-12-03, qui l'abandonnait faute d'accès, est
      levée : EOG avait bien fermé l'accès gratuit, mais l'enregistrement Earth Engine
      a été validé depuis. L'exigence « au moins une source alternative réellement
      exploitée » est satisfaite
- [~] **Étape 7** — tourisme : source ouverte intégrée, mais 1 territoire sur 8
      seulement, et en millésime 2019

**État des données réelles au 2026-12-08 : 33 cellules sur 40 (82 %).**
`unemployment_rate`, `population`, `establishment_count` et `night_lights` sont
renseignés pour les 8 territoires. Les trois premiers passent les contrôles de
cohérence contre le chiffre régional publié. Seul `tourism_activity` reste partiel,
et sa lacune est documentée dans `data_quality_report.json`.

> ⚠️ **`night_lights` est une densité, pas une quantité.** C'est une radiance moyenne
> par unité de surface : un petit territoire très urbain sort haut, une province
> étendue dont la ville est noyée dans la campagne sort bas. Sur les 8 territoires, la
> moyenne corrèle à +0,45 avec la population, le total à +0,88. À présenter comme une
> intensité d'urbanisation, jamais comme un classement de poids économique.

> ⚠️ **`tourism_activity` : une seule valeur, et elle date de 2019.** La source publie
> par « destination touristique », pas par province : sur 12 destinations marocaines,
> une seule appartient à la région. Et son dernier millésime, 2020, est l'année de la
> pandémie (−71 %), donc inutilisable. L'interface **doit afficher l'année** portée par
> `yr_tourism_activity`, et dire qu'une case vide signifie « non mesuré », pas « zéro ».

> ⚠️ Le taux de chômage affiché vient du **recensement**, pas de l'Enquête sur la
> Main-d'œuvre. Les deux mesures existent, diffèrent nettement, et ne doivent jamais
> être présentées côte à côte sans préciser laquelle est laquelle.
