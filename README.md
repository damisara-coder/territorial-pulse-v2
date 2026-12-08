<div align="center">

# 🌍 Territorial Pulse

### Baromètre de l'économie territoriale au Maroc
**MVP · Région Tanger–Tétouan–Al Hoceïma · 8 préfectures et provinces**

*Projet Datathon 2026 — ENSA Tanger · FST Tanger*

<br/>

<!-- Langages & données -->
<img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11"/>
<img src="https://img.shields.io/badge/pandas-2.1+-150458?logo=pandas&logoColor=white" alt="pandas"/>
<img src="https://img.shields.io/badge/NumPy-1.26+-013243?logo=numpy&logoColor=white" alt="NumPy"/>
<img src="https://img.shields.io/badge/scikit--learn-K--Means%20·%20ACP-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn"/>
<img src="https://img.shields.io/badge/Shapely-2.0-6A1B9A?logo=python&logoColor=white" alt="Shapely"/>
<br/>
<!-- Sources -->
<img src="https://img.shields.io/badge/HCP-RGPH%202024%20·%20CEE%202024-135E6E" alt="HCP"/>
<img src="https://img.shields.io/badge/Google%20Earth%20Engine-VIIRS%20V2.2-4285F4?logo=googleearthengine&logoColor=white" alt="Google Earth Engine"/>
<img src="https://img.shields.io/badge/NASA%20%2F%20NOAA-VIIRS%202023-E03C31?logo=nasa&logoColor=white" alt="NASA NOAA VIIRS"/>
<img src="https://img.shields.io/badge/OpenStreetMap-ODbL-7EBC6F?logo=openstreetmap&logoColor=white" alt="OpenStreetMap"/>
<br/>
<!-- Application -->
<img src="https://img.shields.io/badge/FastAPI-11%20endpoints-009688?logo=fastapi&logoColor=white" alt="FastAPI"/>
<img src="https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white" alt="Pydantic v2"/>
<img src="https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white" alt="React 19"/>
<img src="https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white" alt="TypeScript"/>
<img src="https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white" alt="Vite 7"/>
<img src="https://img.shields.io/badge/Tailwind%20CSS-4-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind CSS 4"/>
<img src="https://img.shields.io/badge/D3-carte%20choroplèthe-F9A03C?logo=d3&logoColor=white" alt="D3"/>
<br/>
<!-- Qualité -->
<img src="https://img.shields.io/badge/Données%20réelles-33%2F40%20·%2082,5%25-1B8A9E" alt="Couverture"/>
<img src="https://img.shields.io/badge/Contrôles%20qualité-8%2F8%20PASS-2E7D32" alt="Qualité 8/8"/>
<img src="https://img.shields.io/badge/pytest-54%20+%20156-0A9EDC?logo=pytest&logoColor=white" alt="pytest"/>
<img src="https://img.shields.io/badge/Vitest-71-6E9F18?logo=vitest&logoColor=white" alt="Vitest"/>
<img src="https://img.shields.io/badge/Provenance-SHA--256-C8811A" alt="SHA-256"/>

<br/><br/>

> **« Une valeur manquante, énoncée et expliquée, est un résultat ;<br/>une estimation inexpliquée est un passif. »**

[Architecture](#architecture) ·
[Données](#s4) ·
[Analyse](#s5) ·
[API](#s6) ·
[Interface](#s7) ·
[Tests](#s8) ·
[Démarrage](#s12)

</div>

---

<a id="apercu"></a>

## En un coup d'œil

<div align="center">

| Données réelles | Source satellitaire | Classement | Tests | Qualité |
|:---:|:---:|:---:|:---:|:---:|
| **33 / 40** cellules<br/>**82,5 %** | VIIRS **8 / 8**<br/>via Google Earth Engine | Tanger-Assilah **88,7**<br/>Ouezzane **17,0** | **281** tests<br/>automatisés | **8 / 8** contrôles<br/>écart **0** aux totaux |

</div>

**Territorial Pulse** est un prototype complet, de bout en bout, qui :

1. **collecte** des données publiques réelles (HCP, Observatoire du Tourisme, satellite VIIRS, OpenStreetMap) pour les 8 territoires de la région ;
2. **contrôle** leur qualité automatiquement et les confronte aux totaux régionaux publiés ;
3. **les transforme** en un indice composite, le **Territorial Pulse Index (TPI)**, et en analyses d'aide à la décision (robustesse, typologie, recommandations, crash-test géopolitique, optimisation budgétaire) ;
4. **les sert** via une API typée à une interface web cartographique qui n'affiche jamais un chiffre sans sa nature, son année et ses limites.

---

<a id="architecture"></a>

## Architecture du système

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Architecture de Territorial Pulse" width="100%"/>
</p>

<sub>Chaque flèche est un fichier ou un appel HTTP au format documenté : chaque couche peut être remplacée ou testée indépendamment. Version PNG : <a href="docs/assets/architecture.png"><code>docs/assets/architecture.png</code></a>.</sub>

```mermaid
flowchart LR
    subgraph S["Sources publiques"]
        HCP1["HCP · RGPH 2024"]
        HCP2["HCP · CEE 2024"]
        OBS["Observatoire du Tourisme<br/>(PDF · saisie manuelle)"]
        GEE["NOAA VIIRS<br/>via Google Earth Engine"]
        OSM["geoBoundaries / OSM"]
    end
    subgraph P["data_pipeline/"]
        F["fetcher<br/>cache + SHA-256"] --> T["transform<br/>contrat v0.3.0"] --> Q{"quality_report<br/>8 contrôles"}
    end
    subgraph D["data/processed/"]
        CSV[("CSV · JSON · XLSX")]
    end
    subgraph A["analytics/"]
        TPI["TPI · robustesse · typologie<br/>règles · crash-test · optimiseur"]
    end
    subgraph B["backend/ FastAPI"]
        API["11 endpoints GET"]
    end
    subgraph U["frontend/ React"]
        MAP["Carte · Analyses · Décisions"]
    end
    HCP1 & HCP2 & OSM --> F
    OBS & GEE -->|dépôt tracé| T
    Q -->|exit 0| CSV --> TPI -->|outputs/analytics.json| API -->|REST typé| MAP
```

---

<a id="sommaire"></a>

## Table des matières

<details open>
<summary><b>Afficher / masquer</b></summary>

1. [Contexte et problématique](#s1)
2. [Équipe et méthode de travail](#s2)
3. [Les choix d'architecture](#s3)
4. [Ingénierie des données](#s4)
5. [Moteur d'analyse](#s5)
6. [API backend](#s6)
7. [Frontend](#s7)
8. [Tests et assurance qualité](#s8)
9. [Résultats clés](#s9)
10. [Limites connues](#s10)
11. [Feuille de route](#s11)
12. [Démarrage rapide](#s12)
13. [Structure du dépôt](#s13)
14. [Chronologie](#s14)
15. [Avertissements d'interprétation](#s15)

</details>

---

<a id="s1"></a>

## 1. Contexte et problématique

Les décideurs régionaux doivent répondre à des questions simples : **quels territoires se portent bien, lesquels décrochent, et que deviendrait chacun d'eux si les conditions changeaient ?**

En pratique, les données nécessaires sont difficiles à exploiter :

| Obstacle | Exemple concret |
|---|---|
| **Dispersion** | HCP, portails open data, observatoires, produits satellitaires |
| **Niveaux géographiques hétérogènes** | national, régional, provincial, communal, *par destination touristique* |
| **Millésimes différents** | recensement 2024, tourisme 2019 puis 2024, satellite 2023 |
| **Accès conditionné** | comptes requis, accès programmatique devenu payant |

La solution naïve — interpoler, emprunter une année voisine, répartir un chiffre régional entre les provinces — produit un tableau de bord *d'apparence* complète, mais aux chiffres indéfendables. **Territorial Pulse prend le parti inverse.**

> [!IMPORTANT]
> **Principe directeur.** Une valeur manquante assumée vaut mieux qu'une estimation silencieuse. Chaque valeur affichée est rattachée à un fichier source, une URL, une date de téléchargement, une période de référence et un niveau géographique. Chaque cellule vide est documentée avec sa raison.

### Objectifs

| # | Objectif | Livrable |
|:-:|---|---|
| 1 | **Collecter** des données publiques réelles, de façon reproductible et auditable | `data_pipeline/` + fiches de provenance |
| 2 | **Contrôler** la qualité : doublons, manquants, aberrants, cohérence régionale | `data_quality_report.json` |
| 3 | **Analyser** : indice interprétable, robustesse, profils, aide à la décision | `outputs/analytics.json` |
| 4 | **Exposer et visualiser** sans jamais masquer la nature des données | API FastAPI + interface React |

### Périmètre

| ID | Territoire | ID | Territoire |
|---|---|---|---|
| `TNG-01` | Tanger-Assilah | `TNG-05` | Larache |
| `TNG-02` | M'diq-Fnideq | `TNG-06` | Ouezzane |
| `TNG-03` | Tétouan | `TNG-07` | Chefchaouen |
| `TNG-04` | Fahs-Anjra | `TNG-08` | Al Hoceïma |

Cinq indicateurs prévus : **taux de chômage**, **population**, **établissements économiques**, **activité touristique** (nuitées) et **radiance nocturne VIIRS** comme source alternative.

---

<a id="s2"></a>

## 2. Équipe et méthode de travail

| Domaine | Contributeur | Principaux livrables |
|---|---|---|
| **Ingénierie des données** | **Dami Sara** | `data/`, `data_pipeline/`, `docs/` : extraction, cache et provenance, script Earth Engine, saisie manuelle tracée du tourisme, transformation, rapport qualité, classeur Excel, contrat de données v0.3.0, registre des sources |
| **Moteur d'analyse** | **Korchi Alaa** | `analytics/` : TPI, typologie, recommandations, simulateur, crash-test, optimiseur, validation, `outputs/analytics.json` |
| **Backend & frontend** | **Korchi Israe** | `backend/` (FastAPI, endpoint géographique, limites de référence) et `frontend/` (React, TypeScript, carte D3), intégration des trois domaines |

### Développement piloté par le contrat

Avant toute donnée réelle, un **contrat de données** a été figé dans [`docs/api_contract.md`](docs/api_contract.md) : identifiants stables, dictionnaire des indicateurs (unités, domaines valides), schéma JSON, **20 colonnes CSV dans un ordre fixe**, schéma du rapport qualité. Les données fictives de `data/mock/` le respectaient à 100 %, ce qui a permis de développer backend et frontend **en parallèle**, puis de basculer sur les données réelles en changeant un seul chemin de fichier.

> [!NOTE]
> Règle de gouvernance : toute modification d'un nom de champ ou de la structure est **annoncée avant d'être appliquée**. Trois versions (0.1.0 → 0.3.0), **aucun champ renommé** après le gel. Quand la source de la luminosité nocturne a changé, seule la *valeur* de `src_night_lights` a changé (`VIIRS-EOG-V22` → `VIIRS-GEE-V22`).

### Branches

```mermaid
gitGraph
    commit id: "scaffold"
    branch dev
    commit id: "scaffold → dev"
    checkout main
    branch data-pipeline
    commit id: "RGPH · CEE"
    commit id: "VIIRS chain"
    commit id: "expositions"
    branch frontend-api
    commit id: "FastAPI"
    commit id: "React UI"
    commit id: "carte D3"
    checkout data-pipeline
    merge frontend-api id: "data-pipeline-complete"
    commit id: "VIIRS GEE 8/8"
    commit id: "tourisme 2024"
    checkout main
    merge data-pipeline id: "merge 8 déc."
    branch analytics-engine
    commit id: "outputs régénérés"
```

| Branche | État au 8 décembre 2026 |
|---|---|
| `features/analytics-engine` | **État le plus complet** : `main` + sorties d'analyse régénérées — 50 commits (27 Dami Sara · 13 Korchi Alaa · 10 Korchi Israe) |
| `main` | Projet intégré (44 commits) — sorties d'analyse antérieures à la luminosité nocturne |
| `feature/frontend-api` | Première branche d'intégration (jusqu'au 7 déc.) |
| `dev` | Non mise à jour depuis le 4 décembre |

---

<a id="s3"></a>

## 3. Les choix d'architecture

| Couche | Technologies | Rôle | Ce qu'elle **ne fait pas** |
|---|---|---|---|
| **Pipeline** | ![](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) ![](https://img.shields.io/badge/-NumPy-013243?logo=numpy&logoColor=white) ![](https://img.shields.io/badge/-Shapely-6A1B9A) ![](https://img.shields.io/badge/-tifffile-555) | collecte, provenance, transformation, qualité | inventer, interpoler, répartir |
| **Analyse** | ![](https://img.shields.io/badge/-pandas-150458?logo=pandas&logoColor=white) ![](https://img.shields.io/badge/-scikit--learn-F7931E?logo=scikitlearn&logoColor=white) | scores, typologie, scénarios, optimisation | servir des requêtes HTTP |
| **API** | ![](https://img.shields.io/badge/-FastAPI-009688?logo=fastapi&logoColor=white) ![](https://img.shields.io/badge/-Pydantic-E92063?logo=pydantic&logoColor=white) | sert, filtre, assemble | **aucun calcul métier** |
| **Interface** | ![](https://img.shields.io/badge/-React-149ECA?logo=react&logoColor=white) ![](https://img.shields.io/badge/-TypeScript-3178C6?logo=typescript&logoColor=white) ![](https://img.shields.io/badge/-D3-F9A03C?logo=d3&logoColor=white) | affiche, trie, compare | **aucun score recalculé** |

**Deux décisions structurent tout le reste :**

- **Séparation du calcul et de l'affichage.** Toute la logique analytique vit dans `analytics/`. Un chiffre affiché à l'écran se rattache toujours à **un seul endroit**.
- **La nature des données fait partie de chaque réponse.** Chaque réponse de l'API porte un bloc `meta` (`real`, `mock`, `dev_fixture`, `undeclared`). L'interface n'affiche « données réelles » que si **les deux** fichiers (indicateurs et analyse) déclarent `is_mock: false`.

<details>
<summary><b>Taille du code (branche <code>features/analytics-engine</code>)</b></summary>

| Dossier | Langage | Lignes | Tests automatisés |
|---|---|---:|---:|
| `data_pipeline/` | Python | 5 641 | 5 modules |
| `analytics/` | Python | 3 039 | 54 |
| `backend/` | Python | 3 753 | 156 |
| `frontend/src/` | TypeScript / TSX | 8 388 | 71 |
| **Total** | | **20 821** | **281 + 5 modules** |

</details>

---

<a id="s4"></a>

## 4. Ingénierie des données

### 4.1 Les huit règles non négociables

| # | Règle |
|:-:|---|
| 1 | **Aucune valeur inventée.** Donnée introuvable → champ vide, lacune documentée. |
| 2 | **Traçabilité totale** : source, URL, date, période, niveau géographique, fichier d'origine. |
| 3 | **Aucun contournement.** Site bloqué → saisie ou dépôt manuel, avec référence exacte. |
| 4 | **Aucun moissonnage agressif** : délais, cache local, `robots.txt` respecté. |
| 5 | **Aucune suppression silencieuse** : doublons, manquants, aberrants signalés. |
| 6 | **Aucun secret ni gros fichier brut** dans Git. |
| 7 | **Données de test isolées** dans `data/mock/`, marquées fictives. |
| 8 | **Données alternatives = signaux indirects** : limites écrites, pas sous-entendues. |

### 4.2 Les sources

La découverte la plus précieuse : le **portail des résultats du RGPH 2024**, un tableau de bord Apache Superset public, sans authentification, avec export natif et **29 jeux de données**, dont la colonne `Zone` hiérarchique (région → province → commune) est la clé de lecture.

Deux hypothèses du plan initial se sont révélées fausses — **dans le bon sens** :
- le chômage n'est pas seulement régional : le recensement le mesure **jusqu'à la commune** ;
- les établissements ne datent pas de 2019 : la cartographie CEE est de **2024**, alignée sur le recensement.

#### Sources retenues

| `source_id` | Fournisseur | Indicateur | Millésime | Couverture |
|---|---|---|:-:|:-:|
| `HCP-RGPH-2024-POP` | HCP (recensement) | `population` (municipale) | 2024 | 8/8 |
| `HCP-RGPH-2024-ACT` | HCP (recensement) | `unemployment_rate` | 2024 | 8/8 |
| `HCP-CEE-2024` | HCP (cartographie économique) | `establishment_count` + expositions | 2024 | 8/8 |
| `VIIRS-GEE-V22` | NOAA VIIRS via Google Earth Engine | `night_lights` | 2023 | 8/8 |
| `OBS-TOUR-MANUEL` | Observatoire du Tourisme (TDB national déc. 2024, p. 7) | `tourism_activity` | 2024 | 1/8 |
| `GEOBOUNDARIES-MAR-ADM2` | geoBoundaries (ODbL) | polygones des provinces | — | 8/8 |
| ~~`DATAGOV-NUITEES-DEST`~~ | data.gov.ma | *remplacée* (valeur 2019, conservée pour l'historique) | 2019 | — |

#### Sources écartées — avec preuves

| Source | Raison |
|---|---|
| Observatoire du Tourisme (téléchargement automatique) | Compte requis → lecture du document et saisie manuelle avec la page |
| Site du ministère du Tourisme | HTTP 525 (échec TLS) |
| Base régionale du HCP (Tanger) | Injoignable 3 fois : le DNS répond, la connexion expire |
| API Overpass (OpenStreetMap) | `robots.txt` interdit `/api/` — la règle 4 impose de le respecter |
| VIIRS chez l'Earth Observation Group | Accès programmatique **payant depuis le 1ᵉʳ juin 2026**, 3 échecs même avec compte |
| Autres jeux tourisme de data.gov.ma | Millésimes 2010–2020, surtout nationaux |

> [!WARNING]
> **Une erreur repérée et corrigée.** Les rapports PDF de l'observatoire avaient d'abord été notés « publics et archivés ». C'était faux : la *liste* des publications avait été lue, mais aucune page ouverte. Corrigé dans le registre et consigné dans le commit. **Lire un index n'est pas ouvrir le document.**

### 4.3 Le pipeline

<details>
<summary><b>Modules de <code>data_pipeline/</code></b> (cliquer pour déplier)</summary>

| Module | Rôle |
|---|---|
| `config.py` | Toutes les constantes : territoires, ordre des indicateurs, domaines valides, catalogue des sources, table destination→territoire. Aucune « chaîne magique » ailleurs. |
| `fetcher.py` | Client HTTP courtois : délai minimal, cache local, fiche de provenance, **deux SHA-256**, arrêt net sur redirection vers une page de connexion. |
| `geo.py` | Lecture par fenêtre de GeoTIFF et agrégation zonale **sans rasterio ni GDAL**. |
| `extract_rgph.py` | Population, chômage, établissements depuis le portail du recensement. |
| `extract_boundaries.py` | Polygones des provinces ; garde 8 entités sur 75. |
| `extract_tourism.py` | Nuitées data.gov.ma (voie 2019, remplacée). |
| `extract_tourism_manuel.py` | Valide et trace les saisies manuelles ; **refuse toute ligne sans page source**. |
| `earthengine/viirs_zonal.js` | Script Earth Engine : moyenne zonale VIIRS sur nos polygones → CSV de 8 lignes. |
| `extract_viirs_gee.py` | Convertit l'export Earth Engine, avec nombre de pixels et provenance. |
| `extract_viirs.py` | Chaîne locale pour un composite déposé, avec validation complète du raster. |
| `extract_exposure.py` | Expositions aux chocs extérieurs (fichier séparé). |
| `transform.py` | CSV + JSON conformes au contrat, piloté par la configuration. |
| `quality_report.py` | Couverture, lacunes, doublons, aberrants, **8 contrôles**, cohérence province–région. |
| `export_excel.py` | Classeur Excel consolidé de 8 onglets. |
| `run_pipeline.py` | Orchestrateur : **exit 0 seulement si les 8 contrôles passent** (prêt pour la CI). |

</details>

#### Traçabilité par construction

Chaque fichier téléchargé est accompagné d'une **fiche de provenance JSON** : URL, paramètres exacts, date, taille et **deux empreintes SHA-256**. La seconde est *canonique*, calculée sur les lignes triées : le portail du HCP renvoie les mêmes lignes **dans un ordre différent** à chaque appel ; sans elle, chaque contrôle déclencherait une fausse alerte « source modifiée ». Les saisies manuelles ont, elles aussi, leur fiche : document, page et commentaire pour chaque ligne.

#### Rapprochement des noms

« Al Hoceima » ≠ « Al Hoceïma », « Tangier » ≠ « Tanger »… La fonction `normalize()` listait d'abord les caractères à supprimer et a échoué sur une **troisième variante Unicode d'apostrophe** suivie d'espaces. Sa logique a été **inversée** (ne garder que lettres et chiffres) : rapprochement **6/8 → 8/8**.

### 4.4 Obstacles — et comment ils ont été franchis *sans forcer*

Le pipeline s'est **arrêté six fois plutôt que de forcer l'accès**. Quatre épisodes illustrent la démarche :

<details open>
<summary><b>La troncature à 10 000 lignes</b></summary>

Au niveau communal, le quota de 10 000 lignes du portail est saturé et **les lignes provinciales disparaissent** : pour le chômage, *aucune* des 8 provinces n'était présente.

| Approche | Verdict |
|---|---|
| Relever la limite via un paramètre d'URL | Rejetée — manipuler une limite fixée par le site |
| Filtre natif du tableau de bord en GET | Sans effet — 3 exports identiques à l'octet (détecté par le code) |
| POST minimal vers l'endpoint du tableau de bord | Retenue, sur autorisation explicite |

La requête retenue demande **moins** que le tableau de bord lui-même (une région, aucune commune, un indicateur) : **2,3 Mo → 2,6 Ko**, soit ~1 000× moins de charge, et 9 lignes vérifiables à l'œil.

</details>

<details open>
<summary><b>Luminosité nocturne : de l'abandon à un indicateur 8/8</b></summary>

```mermaid
flowchart LR
    A["EOG : compte créé"] --> B["3 échecs<br/>accès payant depuis juin 2026"]
    B --> C["Bascule Google Earth Engine<br/>même produit VIIRS V2.2"]
    C --> D["3 déc. : projet en attente<br/>Q5 : indicateur retiré"]
    D --> E["8 déc. : projet ENREGISTRÉ<br/>≠ API activée"]
    E --> F["8/8 territoires<br/>moyenne zonale côté serveur"]
```

La clé du déblocage : **activer l'API Earth Engine** sur un projet Cloud et **enregistrer ce projet auprès d'Earth Engine** sont deux démarches distinctes. Le service refuse tant que la seconde manque. Le journal des décisions conserve **l'abandon et son annulation**, datés : un journal réécrit après coup ne vaut rien.

</details>

<details open>
<summary><b>Le tourisme derrière un compte</b></summary>

Règle 3 : le pipeline ne crée aucun compte à la place de quelqu'un. Les chiffres sont lus dans le document et saisis dans un modèle ; le convertisseur :
- **refuse** toute ligne sans page source ou sans année ;
- **ne répartit jamais** une destination à cheval sur deux provinces (Tamuda Bay) ;
- considère l'absence de Fahs-Anjra et Ouezzane (non suivis) comme **attendue**.

</details>

<details>
<summary><b>Une bibliothèque bloquée par le système</b></summary>

Une politique Windows refuse de charger les DLL de `rasterio`. Protection système → **non contournée** : l'outil a été changé (`tifffile` en Python pur + `shapely`). Bonus : `tifffile` ne décode que les tuiles demandées — le composite mondial (86 400 × 33 600 px, ~2,9 milliards de valeurs) n'est **jamais chargé en mémoire**, seule une fenêtre de ~600 × 600 px est lue.

</details>

### 4.5 Données produites

| ID | Territoire | Chômage (%) | Population | Établissements | Nuitées | Lumière nocturne |
|---|---|---:|---:|---:|---:|---:|
| | | *2024* | *2024* | *2024* | *2024* | *2023* |
| `TNG-01` | Tanger-Assilah | 15,3 | 1 487 236 | 57 771 | 1 772 044 | 10,88 |
| `TNG-02` | M'diq-Fnideq | 29,0 | 252 283 | 9 719 | — | 10,50 |
| `TNG-03` | Tétouan | 23,3 | 607 887 | 19 907 | — | 1,43 |
| `TNG-04` | Fahs-Anjra | 15,8 | 99 401 | 1 725 | — | 4,72 |
| `TNG-05` | Larache | 20,7 | 508 287 | 14 892 | — | 0,80 |
| `TNG-06` | Ouezzane | 29,6 | 272 113 | 5 433 | — | 0,44 |
| `TNG-07` | Chefchaouen | 16,6 | 411 977 | 6 248 | — | 0,35 |
| `TNG-08` | Al Hoceïma | 24,6 | 369 471 | 8 958 | — | 1,00 |
| | **Région (publié)** | **19,6** | **4 008 655** | **124 653** | | |

<sub>« — » signifie **non mesuré**, jamais zéro. Lumière nocturne : radiance moyenne en nW·cm⁻²·sr⁻¹ sur le polygone du territoire.</sub>

```mermaid
pie showData
    title Cellules du jeu principal (40)
    "Remplies — valeurs réelles" : 33
    "Vides — documentées" : 7
```

**Livrables :** `territorial_data.csv/.json` · `data_quality_report.json` · `sources_catalog.json` · `exposure_data.csv/.json` · **`territorial_pulse_jeu_de_donnees.xlsx`** (8 onglets : vue d'ensemble, table principale, expositions, détail VIIRS, référentiel, dictionnaire, sources & empreintes, contrôle qualité).

> [!CAUTION]
> **La lumière nocturne est une densité, pas une quantité.** C'est une radiance *moyenne* par pixel : un petit territoire très urbain sort aussi haut qu'une grande préfecture. Sur les 8 territoires, la moyenne corrèle à **+0,45** avec la population, le total (moyenne × pixels) à **+0,88**. À lire comme une *intensité d'urbanisation*, jamais comme un poids économique.

| Territoire | Radiance moyenne | Pixels (~464 m) | Population |
|---|---:|---:|---:|
| Tanger-Assilah | 10,88 | 6 113 | 1 487 236 |
| M'diq-Fnideq | 10,50 | 1 475 | 252 283 |
| Fahs-Anjra | 4,72 | 4 248 | 99 401 |
| Tétouan | 1,43 | 11 310 | 607 887 |
| Al Hoceïma | 1,00 | 20 500 | 369 471 |
| Larache | 0,80 | 15 882 | 508 287 |
| Ouezzane | 0,44 | 12 473 | 272 113 |
| Chefchaouen | 0,35 | 22 603 | 411 977 |

### 4.6 Contrôle qualité

| Contrôle | Description | Statut |
|:-:|---|:-:|
| C01 | Clé `(territory_id, year)` unique | Réussi |
| C02 | Les 8 territoires présents | Réussi |
| C03 | Mêmes clés d'indicateurs partout | Réussi |
| C04 | Types conformes au dictionnaire | Réussi |
| C05 | Domaines de valeurs respectés | Réussi |
| C06 | Toute valeur non nulle a une source et une année | Réussi |
| C07 | CSV et JSON strictement cohérents | Réussi |
| C08 | Aucune donnée fictive hors `data/mock/` | Réussi |

**Cohérence avec les totaux régionaux publiés** — la preuve que l'extraction est *correcte*, pas seulement qu'elle *tourne* :

| Indicateur | Somme des provinces | Total régional | Écart |
|---|---:|---:|:-:|
| Population | 4 008 655 | 4 008 655 | **0** |
| Établissements | 124 653 | 124 653 | **0** |
| Emploi permanent | 501 547 | 501 547 | **0** |
| Taux de chômage *(non additif)* | min 15,3 ≤ **19,6** ≤ max 29,6 | | encadré |

Trois valeurs aberrantes (population, établissements et radiance de Tanger-Assilah) sont **signalées et conservées** : avec 8 observations, une métropole n'est pas une erreur.

> [!TIP]
> **Des consignes d'affichage lisibles par le code.** Le bloc `display_guidance` du rapport qualité dit à l'interface quoi afficher (couverture, années, « vide = non mesuré », année obligatoire, distinction « non mesuré » / « faible » sur la carte). Il est **recalculé à chaque exécution** : quand la lumière nocturne est passée de 0/8 à 8/8, ses consignes ont changé d'elles-mêmes.

<details>
<summary><b>Pièges techniques consignés (11)</b></summary>

| Piège | Conséquence si non traité | Traitement |
|---|---|---|
| Orthographes divergentes | Lignes perdues sans bruit | Clé de rapprochement normalisée |
| 3ᵉ apostrophe Unicode + espaces finaux | 2 territoires sur 8 perdus | Normalisation inversée |
| Empreinte instable (ordre des lignes) | Fausse alerte « source modifiée » | Empreinte canonique sur lignes triées |
| Deux populations officielles (municipale / légale) | Jeu incohérent | Choix explicite et documenté |
| Chômage recensement ≠ enquête emploi (19,6 % vs 10,5 % national) | Comparaison trompeuse | Avertissement répété à 3 endroits |
| Fins de ligne CRLF | Diffs illisibles, contrat violé | `.gitattributes` |
| Totaux arrondis avant sommation | Faux écart de 4 emplois | Somme sur valeurs exactes |
| Balises TIFF lues après fermeture | Échec futur | Lecture dans le bloc `with` |
| Earth Engine : API activée, projet non enregistré | Refus du service | Seconde étape identifiée |
| Deux fichiers partagent le `source_id` VIIRS | Mauvais fichier choisi | Motif explicite en configuration |
| Année du tourisme codée en dur, relue vide | C06 aurait dû échouer | Année lue dans la saisie |

</details>

### 4.7 Décisions structurantes

| # | Question | Décision | Justification |
|:-:|---|---|---|
| Q1 | Population municipale ou légale ? | **Municipale** | Confirmée province par province dans la même table |
| Q2 | Quels établissements ? | **À but lucratif** | Mesure l'activité marchande |
| Q3 | Garder VIIRS ? | **Oui** | Seul indicateur possible pour les 8 territoires |
| Q4 | Garder le tourisme à 1/8 ? | **Oui** | Documente une réalité, à condition d'être lu comme tel |
| Q5 | Retirer la lumière nocturne ? | Retirée le 3 déc. → **rétablie le 8 déc.** | Projet Earth Engine enregistré, 8/8 |

**Le millésime du tourisme.** 2020 est l'année de la pandémie (Tanger-Assilah : 1 451 707 → 414 361 nuitées, **−71 %**) : 2019 avait d'abord été retenu. Le 8 décembre, il est remplacé par **2024 : 1 772 044 nuitées** (+9 % vs 2023), désormais aligné sur les autres indicateurs. La couverture reste **1/8** : le document ne liste que 8 destinations pour tout le Maroc, une seule dans la région.

### 4.8 Expositions pour le crash-test

| Canal | Mesuré ? | Constat |
|---|:-:|---|
| Demande européenne | Oui (*proxy*) | Emploi par secteur et taille d'établissement |
| Tourisme européen | Non | Nuitées par destination, 1/8 |
| Transferts des MRE | Non | Aucun indicateur de migration |
| Économie frontalière | Non | Aucune statistique sur Bab Sebta |
| Investissement public | Non | Budgets non ventilés par province |
| Crédit bancaire | Non | Au mieux régional |

| Territoire | Emploi industriel | Dans les établissements de 200+ salariés |
|---|---:|---:|
| **Fahs-Anjra** (Tanger Med) | **85,1 %** | **80,3 %** |
| Tanger-Assilah | 54,2 % | 40,0 % |
| Larache | 31,6 % | 25,2 % |
| Tétouan | 27,0 % | 12,8 % |
| Ouezzane | 19,0 % | 0,0 % |
| Al Hoceïma | 13,2 % | 0,0 % |
| M'diq-Fnideq | 11,9 % | 4,6 % |
| Chefchaouen | 11,7 % | 0,0 % |

Les cinq canaux non couverts sont laissés vides **à dessein** : ils deviennent des **hypothèses explicites d'analyste** dans la couche d'analyse.

---

<a id="s5"></a>

## 5. Moteur d'analyse

```mermaid
flowchart TB
    IN[/"data/processed/territorial_data.csv"/] --> N["Normalisation<br/>/10k hab · log · bornes P2–P98 ±15 % · min–max"]
    N --> TPI["Territorial Pulse Index"]
    TPI --> R["Robustesse<br/>2 000 tirages · ACP · entropie"]
    TPI --> K["Typologie<br/>K-Means k=3"]
    TPI --> RU["Règles explicables<br/>7 règles"]
    TPI --> SIM["Simulateur<br/>« et si ? » + inverse"]
    TPI --> ST["Crash-test<br/>7 scénarios"]
    TPI --> OPT["Optimiseur<br/>budget 500 MDH"]
    R & K & RU & SIM & ST & OPT --> OUT[/"outputs/analytics.json"/]
```

### 5.1 Le Territorial Pulse Index

$$
\text{TPI} = 0{,}30\,E + 0{,}25\,B + 0{,}20\,T + 0{,}15\,L + 0{,}10\,G
$$

| Symbole | Composante | Indicateur | Statut |
|:-:|---|---|:-:|
| $E$ | Emploi | taux de chômage (inversé) | mesuré |
| $B$ | Dynamisme entrepreneurial | établissements / 10 000 hab. | mesuré |
| $T$ | Tourisme | nuitées | exclu (1/8 < 50 %) |
| $L$ | Lumière nocturne | radiance VIIRS | mesuré |
| $G$ | Signaux web | intérêt de recherche | non disponible |

Quand des composantes manquent, les poids sont **renormalisés** et la **couverture** est exposée :

$$
\text{TPI}_i = \frac{\sum_{c\in A_i} w_c\,S_{c,i}}{\sum_{c\in A_i} w_c}
\qquad
\text{couverture}_i = \sum_{c\in A_i} w_c
$$

**Garde-fous :** indicateur exclu si mesuré dans moins de 50 % des territoires · indice **fiable** seulement si couverture ≥ 60 % · report d'une valeur limité à 3 mois, signalé « périmé » · **jamais de faux score** pour une valeur manquante.

> [!NOTE]
> **Ce que l'indice mesure réellement aujourd'hui** : 3 composantes, soit **0,30 + 0,25 + 0,15 = 70 %** du poids nominal, **au-dessus du seuil de 60 %** → tous les territoires sont `reliable = true`. Réserve : le seuil est franchi grâce à un signal *indirect* qui mesure une densité d'éclairage.

### 5.2 Le classement

TPI régional **49,7** · écart premier–dernier **71,7 points**

| Rang | Territoire | TPI | | $E$ | $B$ | $L$ | Intervalle de rang |
|:-:|---|---:|---|---:|---:|---:|:-:|
| 1 | **Tanger-Assilah** | **88,7** | `█████████████████▋` | 88,8 | 88,6 | 88,6 | [1, 1] |
| 2 | Fahs-Anjra | 56,7 | `███████████▎` | 86,1 | 17,7 | 62,6 | [2, 5] |
| 3 | M'diq-Fnideq | 56,2 | `███████████▏` | 14,3 | 87,6 | 87,5 | [2, 6] |
| 4 | Tétouan | 50,8 | `██████████▏` | 45,3 | 68,5 | 32,1 | [3, 5] |
| 5 | Larache | 50,5 | `██████████` | 59,5 | 57,1 | 21,3 | [3, 5] |
| 6 | Chefchaouen | 41,2 | `████████▏` | 81,8 | 10,5 | 11,2 | [4, 7] |
| 7 | Al Hoceïma | 36,2 | `███████▏` | 38,3 | 40,5 | 25,2 | [6, 7] |
| 8 | Ouezzane | 17,0 | `███▍` | 11,1 | 26,4 | 13,4 | [8, 8] |

> [!WARNING]
> **Ce qu'a changé l'ajout de la lumière nocturne.** Les extrémités ne bougent pas, le milieu si : **Fahs-Anjra 4ᵉ → 2ᵉ**, **M'diq-Fnideq 6ᵉ → 3ᵉ**, Larache 2ᵉ → 5ᵉ, Tétouan 3ᵉ → 4ᵉ. Les petits territoires densément éclairés ont une radiance moyenne élevée ; les grandes provinces rurales, faible. Conséquence fidèle des données — mais reflet d'une *intensité d'urbanisation* plus que d'un poids économique.

### 5.3 Robustesse face au choix des poids

| Territoire | Médiane | P5 | P95 | P(top 3) | P(bottom 3) |
|---|:-:|:-:|:-:|:-:|:-:|
| Tanger-Assilah | 1 | 1 | 1 | **1,00** | 0,00 |
| Fahs-Anjra | 2 | 2 | 5 | 0,77 | 0,00 |
| M'diq-Fnideq | 3 | 2 | 6 | 0,74 | 0,12 |
| Tétouan | 4 | 3 | 5 | 0,23 | 0,02 |
| Larache | 4 | 3 | 5 | 0,21 | 0,00 |
| Chefchaouen | 6 | 4 | 7 | 0,05 | 0,86 |
| Al Hoceïma | 7 | 6 | 7 | 0,00 | 1,00 |
| Ouezzane | 8 | 8 | 8 | 0,00 | **1,00** |

| Méthode | $w_E$ | $w_B$ | $w_L$ | Autres | ρ de Spearman vs expert |
|---|:-:|:-:|:-:|:-:|:-:|
| Expert | 0,30 | 0,25 | 0,15 | 0,30 | 1,000 |
| Poids égaux | 0,20 | 0,20 | 0,20 | 0,40 | 0,952 |
| ACP | 0,023 | 0,492 | 0,486 | 0 | 0,857 |
| Entropie | 0,288 | 0,303 | 0,408 | 0 | 0,952 |

**Lecture :** les extrêmes sont solides (1ᵉʳ et 8ᵉ à **chaque** tirage), le milieu ne l'est pas (3 territoires sur 8 seulement restent à ±1 rang). D'où un classement communiqué en **haut / milieu / bas** avec intervalle de rang. L'ACP ne met presque rien sur l'emploi : entreprises et lumière varient ensemble, l'emploi suit un autre schéma.

### 5.4 Typologie — trois profils (K-Means, k = 3, silhouette 0,315)

| Profil | Territoires | TPI moyen | Force / faiblesse |
|---|---|:-:|---|
| **Dense et lumineux, emploi plus faible** | Tanger-Assilah, M'diq-Fnideq | 72,4 | Lumière / emploi |
| **Emploi solide, peu d'entreprises** | Fahs-Anjra, Chefchaouen | 48,9 | Emploi / entreprises |
| **Double fragilité** | Tétouan, Larache, Ouezzane, Al Hoceïma | 38,6 | Entreprises / lumière |

<sub>Les libellés décrivent le **centre** du groupe : « emploi plus faible » vient de M'diq-Fnideq (14,3), pas de Tanger-Assilah (88,8). L'API renvoie aussi l'explication propre à chaque territoire.</sub>

### 5.5 Recommandations — un système expert explicable

**7 règles** explicites → **7 recommandations** générées sur les données actuelles (contre 4 avant la lumière nocturne). Chacune porte la règle déclenchée, les chiffres qui la justifient et l'avertissement *« une piste à étudier, pas une décision automatique »*.

| Règle | Déclenchée pour |
|---|---|
| Emploi < 40 **et** entreprises < 40 | Ouezzane |
| Pire scénario du crash-test ≥ 8 points de perte | M'diq-Fnideq, Tétouan |
| Écart lumière / emploi > 35 points | M'diq-Fnideq, Larache, Chefchaouen |
| TPI > 65 et stable | Tanger-Assilah |

### 5.6 Simulateur et priorité d'investissement

Le simulateur répond à **« et si ? »** avec exactement les mêmes bornes et poids que l'indice. Son **inverse** indique l'effort nécessaire pour gagner 5 points : une baisse du chômage de **~7 %** (Ouezzane, M'diq-Fnideq) à **~14 %** (Fahs-Anjra) ; pour Tanger-Assilah, il signale honnêtement que ce levier seul **ne suffit pas** (93,5 atteignable < 93,7 visé).

**Priorité d'investissement :** 1. Ouezzane · 2. Al Hoceïma · 3. Chefchaouen · 4. Tétouan · 5. Larache · 6. M'diq-Fnideq · 7. Tanger-Assilah · 8. Fahs-Anjra

### 5.7 Crash-test géopolitique

Mesurer non plus la **santé** d'un territoire, mais son **immunité** — l'équivalent territorial des stress tests bancaires.

$$
\Delta_j = \sum_k \text{exposition}_k \times \text{choc}_k \times \text{élasticité}_{k,j}
$$

**7 scénarios :** récession zone euro · crise diplomatique avec l'Espagne · fermeture durable de Bab Sebta · chute des transferts · resserrement du crédit · coupe de l'investissement public · *nearshoring* européen et Mondial 2030 (favorable).

| Territoire | Perte moyenne | | Résilience | Pire scénario | Profil |
|---|---:|---|:-:|---|---|
| M'diq-Fnideq | −7,80 | `████████` | 0,0 | Fermeture frontière (−20,6) | Fort mais exposé |
| Tétouan | −7,64 | `████████` | 2,5 | Fermeture frontière (−19,8) | Fort mais exposé |
| Tanger-Assilah | −2,46 | `██` | 82,8 | Crise diplomatique | Fort mais exposé |
| Al Hoceïma | −2,45 | `██` | 82,9 | Chute des transferts | Double vulnérabilité |
| Fahs-Anjra | −2,05 | `██` | 89,1 | Récession zone euro | Fort et résilient |
| Chefchaouen | −1,66 | `█` | 95,2 | Crise diplomatique | Fragile mais abrité |
| Larache | −1,46 | `█` | 98,3 | Récession zone euro | Fragile mais abrité |
| Ouezzane | −1,35 | `█` | 100,0 | Coupe investissement public | Fragile mais abrité |

> [!CAUTION]
> **Quel crédit accorder au crash-test ?** Un seul canal sur six est **mesuré**. Le constat mesuré est étroit mais solide : **Fahs-Anjra est le plus exposé à la demande européenne** (85 % d'emploi industriel). Le constat phare — M'diq-Fnideq et Tétouan perdent le plus — vient du canal frontalier, **non mesuré**. C'est une simulation conditionnelle, pas une prévision.

### 5.8 Optimiseur budgétaire

Répartition de **500 MDH** entre provinces et 5 leviers (formation, entrepreneuriat, tourisme, infrastructures, numérique), rendements décroissants, algorithme glouton marginal par tranches de 5 MDH :

$$
\max \sum_i \text{part pop.}_i \times (1 + \lambda\,\text{besoin}_i) \times \Delta\text{TPI}_i
$$

| Répartition (λ = 1) | Objectif | Gain moyen de TPI | Variation de l'écart |
|---|:-:|:-:|:-:|
| **Optimisée** | **6,88** | **4,57** | **−8,16** |
| Saupoudrage égal | 3,59 | 2,37 | −4,39 |
| Prorata population | 3,39 | 2,40 | −0,84 |

**+92 %** par rapport à la meilleure répartition naïve · 420 MDH en formation, 70 en infrastructures, 10 en entrepreneuriat.

| Territoire | Budget (MDH) | TPI avant → après | Gain |
|---|---:|:-:|---:|
| Tétouan | 100 | 50,8 → 56,9 | +6,2 |
| Tanger-Assilah | 75 | 88,7 → 90,5 | +1,8 |
| **Ouezzane** | 75 | 17,0 → 27,0 | **+10,0** |
| Al Hoceïma | 70 | 36,2 → 43,2 | +7,0 |
| M'diq-Fnideq | 65 | 56,2 → 66,0 | +9,9 |
| Larache | 60 | 50,5 → 55,0 | +4,5 |
| Chefchaouen | 45 | 41,2 → 44,7 | +3,5 |
| Fahs-Anjra | 10 | 56,7 → 59,8 | +3,1 |

**Frontière efficacité ↔ équité** : passer de λ = 0 à λ = 5 coûte **0,41 point** de gain moyen et réduit l'écart entre provinces de **7,0 points** supplémentaires. *L'outil ne décide pas : il montre le prix de l'équité.*

### 5.9 Les composantes d'IA — sans survendre

| Étape | Composante | Technique | Sur données réelles |
|---|---|---|---|
| Mesurer | Pondération apprise | ACP, entropie | Disponible ; ρ ≥ 0,86 |
| Mesurer | Typologie | K-Means | Disponible ; 3 groupes, silhouette 0,32 |
| Anticiper | Nowcast du chômage | Ridge vs boosting vs forêt vs naïf | Démo sur données fictives (24 mois requis) |
| Anticiper | Explication des estimations | Contributions linéaires (≈ SHAP) | Démo sur données fictives |
| Anticiper | Détection des décrochages | Anomalies robustes | Démo sur données fictives |
| Agir | Recommandations | Système expert | Disponible ; 7 règles, 7 générées |
| Agir | Optimiseur | Optimisation prescriptive | Disponible ; +92 % |
| Agir | Simulation & crash-test | Scénarios | Disponible ; 7 scénarios |

<sub>Le jeu actuel est une photographie annuelle (2024). Nous ne revendiquons **aucun** résultat de prévision.</sub>

---

<a id="s6"></a>

## 6. API backend

![](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white) ![](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white) ![](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white) ![](https://img.shields.io/badge/OpenAPI-Swagger-85EA2D?logo=swagger&logoColor=black)

**Cinq principes :** 1. aucun calcul métier · 2. objets imbriqués intacts · 3. manquant = `null`, jamais estimé · 4. bloc `meta` partout · 5. dégradation maîtrisée (`analytics: null`, `available: false` pour la carte).

| Endpoint | Rôle |
|---|---|
| `GET /api/health` | État des sources et incohérences |
| `GET /api/regions` | Régions et nombre de territoires |
| `GET /api/territories` | Liste filtrable (région, année) |
| `GET /api/dashboard/{territory_id}` | Indicateurs, sources, années, analyse, rang |
| `GET /api/indicators/{territory_id}` | Historique des indicateurs |
| `GET /api/ranking` | Classement + intervalles de rang + non classés |
| `GET /api/compare?ids=…` | Comparaison de 2 à 5 territoires |
| `GET /api/recommendations/{territory_id}` | Recommandations d'un territoire |
| `GET /api/recommendations` | Toutes, filtrables par priorité |
| `GET /api/analytics/summary` | Méthodologie, synthèse, typologie |
| `GET /api/geo/territories` | Polygones pour la carte + provenance |

**Gestion des erreurs :** format unique (`code`, `message`, `details`) · `404` inconnu · `422` paramètre invalide · `503` fichier absent ou non conforme · `500` générique, détail journalisé côté serveur uniquement. Les ex æquo partagent le rang (1, 2, 2, 4) ; les territoires sans score ne sont **jamais classés derniers**.

**Limites pour la carte :** configuration → extraction geoBoundaries → fichier de référence versionné `tta_provinces.geojson` (OSM, ODbL). Contrôles consignés : 12 villes de référence dans le bon territoire, **Ceuta dans aucun**, et **95,7 %** d'accord avec les communes officielles du HCP sur une grille de 0,01°.

---

<a id="s7"></a>

## 7. Frontend

![](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white) ![](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white) ![](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white) ![](https://img.shields.io/badge/Tailwind-4-06B6D4?logo=tailwindcss&logoColor=white) ![](https://img.shields.io/badge/React%20Router-7-CA4245?logo=reactrouter&logoColor=white) ![](https://img.shields.io/badge/D3-geo%20·%20zoom%20·%20scale-F9A03C?logo=d3&logoColor=white)

| Page | Contenu |
|---|---|
| **Aperçu** | Chiffres clés, **carte choroplèthe**, classement avec intervalles |
| **Analyses** | Matrices composantes & crash-test (heatmaps), nuage de points, radar, filtre par profil |
| **Comparer** | 2 à 5 territoires côte à côte |
| **Décisions** | Recommandations (règle, preuves, avertissement), crash-test, optimiseur |
| **Territoires** | Fiche complète par territoire |
| **Méthodologie** | Formule, poids, normalisation, indicateurs mesurés vs en attente |

**Transversal :** recherche globale · filtre par profil · **mode présentation** au clavier pour la soutenance · export CSV (valeurs exactes de l'API) et PNG.

**Les principes du projet, portés jusqu'à l'écran :**
- Valeur manquante = **« Non mesuré »**, jamais 0 (composant `MissingValue`)
- Badge + bandeau hachuré dès qu'une donnée fictive ou non déclarée apparaît
- Millésime affiché quand il diffère de l'année de référence (lumière nocturne : 2023)
- Limites d'interprétation issues du contrat de données
- Contraste texte ≥ 4,5:1 et bordures ≥ 3:1 vérifiés
- Types TypeScript en **parité testée** avec les schémas Pydantic

**La carte :** choroplèthe à 5 classes, zoom et sélection, étiquettes déportées pour les petits territoires, provinces voisines en contexte, clic → fiche du territoire, **grille de remplacement** si les limites manquent.

---

<a id="s8"></a>

## 8. Tests et assurance qualité

| Suite | Outil | Résultat |
|---|---|:-:|
| Moteur d'analyse | ![](https://img.shields.io/badge/-pytest-0A9EDC?logo=pytest&logoColor=white) | **54** réussis |
| Backend (unitaires, contrat, HTTP, géographie) | ![](https://img.shields.io/badge/-pytest-0A9EDC?logo=pytest&logoColor=white) | **156** réussis |
| Frontend (logique, client, graphiques, carte) | ![](https://img.shields.io/badge/-Vitest-6E9F18?logo=vitest&logoColor=white) | **71** réussis (14 fichiers) |
| Vérification de types | ![](https://img.shields.io/badge/-TypeScript-3178C6?logo=typescript&logoColor=white) | aucune erreur |
| Pipeline (5 modules) | ![](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) | exit 0 |
| Qualité des données | `run_pipeline` | **8 / 8** |

**Des tests conçus pour attraper de vrais défauts :**
- le test VIIRS construit un raster avec un **dégradé ouest→est** : si le découpage par polygone cassait, toutes les provinces auraient la même moyenne ;
- 4 des 5 tests de la saisie touristique vérifient des **refus** ;
- `data/raw/` est redirigé vers un dossier temporaire : aucun fichier fabriqué ne peut contaminer les vraies données ;
- bogues réels détectés : chemin cassé hors projet, balises TIFF lues après fermeture, année du tourisme vide.

---

<a id="s9"></a>

## 9. Résultats clés

| | Résultat |
|:-:|---|
| 1 | **Un jeu réel et traçable** — 33/40 cellules, chacune liée à un fichier ou une page, une date, une empreinte ; 4 indicateurs complets, 3 exactement égaux aux totaux publiés. |
| 2 | **Une source alternative vraiment exploitée** — radiance VIIRS sur les 8 territoires, limites d'interprétation *mesurées* (+0,45 vs +0,88). |
| 3 | **Des disparités fortes et structurées** — chômage de 15,3 % à 29,6 % ; des profils que la typologie rend explicites. |
| 4 | **Extrêmes robustes, milieu mouvant** — d'où des intervalles de rang plutôt qu'une liste stricte. |
| 5 | **Une aide à la décision démontrable de bout en bout** — sur données réelles, via l'API et la carte, hypothèses énoncées. |
| 6 | **Un principe qui a tenu sous la pression** — 6 arrêts plutôt que forcer, un indicateur récupéré par une voie légitime. |

> L'apport distinctif tient moins à un chiffre qu'à **la discipline autour des chiffres** : provenance, lacunes explicites, intervalles de rang, hypothèses étiquetées.

---

<a id="s10"></a>

## 10. Limites connues

*Listées sans les atténuer.*

| Limite | Portée |
|---|---|
| Lumière nocturne = densité | Favorise les petits territoires urbains ; millésime 2023 |
| Tourisme à 1/8 | Source limitée à 8 destinations nationales ; saisie manuelle à relire |
| Fiabilité de l'indice | 70 % mesuré, mais une composante est indirecte |
| Un seul point dans le temps | Pas de tendance, de nowcast ni d'alertes sur données réelles |
| Petit panel | Scores relatifs aux 8 territoires |
| Poids d'expert | Atténués par la robustesse, pas éliminés |
| Libellés de typologie | Décrivent les centres de groupe ; silhouette 0,32 |
| Crash-test | 5 canaux sur 6 et toutes les élasticités sont des hypothèses |
| Optimiseur | Effets des leviers supposés ; poids démographique influent |
| Chômage du recensement | ≠ enquête emploi : toujours nommer la mesure |
| Limites administratives | OSM, légers écarts possibles avec le HCP 2024 |
| État du dépôt | `main` sert encore les sorties d'analyse antérieures à la lumière nocturne ; `dev` en retard |

---

<a id="s11"></a>

## 11. Feuille de route

- [ ] **Fusionner** `features/analytics-engine` dans `main`, aligner `dev`, ajouter `OBS-TOUR-MANUEL` au catalogue des sources
- [ ] **Lumière nocturne en masse** : ajouter le total (moyenne × pixels) au contrat ; rafraîchir avec le millésime 2024
- [ ] **Dimension temporelle** : créations d'entreprises, offres d'emploi, recherches web, VIIRS antérieurs → tendances, alertes, nowcast (24 mois)
- [ ] **Retenter la base régionale du HCP** : seule piste pour le tourisme provincial
- [ ] **Calibrer** crash-test et optimiseur (douanes, transferts, crédit, évaluations ; choc réel de 2020–2022)
- [ ] **Étendre** à d'autres régions (changer la région dans la configuration)
- [ ] **Intégration continue** : brancher les suites de tests sur un workflow automatisé
- [x] ~~Carte choroplèthe~~ — livrée le 5 décembre
- [x] ~~Indicateur satellitaire 8/8~~ — livré le 8 décembre

---

<a id="s12"></a>

## 12. Démarrage rapide

```bash
git clone https://github.com/damisara-coder/territorial-pulse-v2.git
cd territorial-pulse-v2
git checkout features/analytics-engine   # état le plus complet
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
```

<details open>
<summary><b>Pipeline de données</b></summary>

```bash
pip install -r data_pipeline/requirements.txt
python -m data_pipeline.scripts.run_pipeline                 # collecte + transformation + qualité
python -m data_pipeline.scripts.run_pipeline --sans-reseau   # rejouer sans réseau
python -m data_pipeline.scripts.extract_viirs_gee            # convertir l'export Earth Engine
python -m data_pipeline.scripts.extract_tourism_manuel       # vérifier la saisie du tourisme
python -m data_pipeline.scripts.export_excel                 # classeur Excel consolidé
```

</details>

<details open>
<summary><b>Moteur d'analyse</b></summary>

```bash
pip install -r analytics/requirements.txt
python -m analytics.pipeline.run --input data/processed/territorial_data.csv
pytest analytics/tests
```

</details>

<details open>
<summary><b>Backend + Frontend</b></summary>

```bash
# Terminal 1 — API (Swagger : http://localhost:8000/docs)
cd backend && pip install -r requirements.txt && pytest
uvicorn main:app --reload --env-file .env

# Terminal 2 — Interface (http://localhost:5173), Node.js >= 20.19
cd frontend && npm install && npm test
npm run dev
```

</details>

---

<a id="s13"></a>

## 13. Structure du dépôt

```text
territorial-pulse-v2/
├── data/
│   ├── raw/            fichiers sources (non versionnés) + fiches de provenance (versionnées)
│   ├── processed/      CSV · JSON · Excel · rapport qualité · catalogue · expositions
│   └── mock/           données FICTIVES, is_mock = true
├── data_pipeline/      config · fetcher · geo · earthengine/ · scripts/ · tests/
├── analytics/          core/ · models/ · analysis/ · decision/ · pipeline/ · tests/
├── backend/            api/ · core/ · services/ · fixtures/ · reference/geo/ · tests/
├── frontend/           src/{pages, components, charts, maps, context, services, lib}
├── outputs/            analytics.json et vues dérivées
└── docs/               api_contract.md · data_sources.md · rapport_data_engineering.md
```

---

<a id="s14"></a>

## 14. Chronologie

```mermaid
gantt
    title Territorial Pulse — 30 novembre → 8 décembre 2026
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m
    section Données
    Contrat figé · RGPH · CEE · chômage débloqué   :done, d1, 2026-11-30, 1d
    Expositions crash-test · rapport data           :done, d2, 2026-12-01, 1d
    EOG payant → bascule Earth Engine               :done, d3, 2026-12-02, 1d
    Q5 — lumière nocturne retirée                   :crit, d4, 2026-12-03, 1d
    Earth Engine enregistré · VIIRS 8/8 · tourisme 2024 · Excel :done, d5, 2026-12-08, 1d
    section Analyse
    Moteur d'analyse intégré                        :done, a1, 2026-12-03, 2d
    Sorties régénérées sur les données finales      :done, a2, 2026-12-08, 1d
    section Application
    API FastAPI                                     :done, b1, 2026-12-02, 1d
    Interface React                                 :done, b2, 2026-12-03, 2d
    Refonte · carte choroplèthe · endpoint geo      :done, b3, 2026-12-05, 1d
    Page Méthodologie (mesuré vs en attente)        :done, b4, 2026-12-07, 1d
    section Intégration
    Fusion dans main                                :milestone, m1, 2026-12-08, 0d
```

---

<a id="s15"></a>

## 15. Avertissements d'interprétation

| Indicateur | Limite à énoncer **chaque fois** qu'il est affiché |
|---|---|
| Taux de chômage | Recensement (provincial, 2024) ≠ enquête emploi (régionale, trimestrielle) : nommer la mesure |
| Établissements / 10 000 hab. | À but lucratif seulement ; un stock, pas un flux |
| Nuitées | Hébergements classés seulement ; par destination ; saisonnières ; sous-estiment le rural ; saisie manuelle |
| Lumière nocturne | Signal indirect ; densité, pas quantité ; sature en centre-ville ; sensible aux nuages, à la lune, à l'éclairage public et au LED ; millésime 2023 à afficher |
| Créations d'entreprises *(prévu)* | Rien sur la survie ; effets de régularisation |
| Offres d'emploi *(prévu)* | Biais urbain et qualifié ; informel invisible |
| Intérêt de recherche web *(prévu)* | Indice relatif, échantillonné ; pas une transaction |

---

<div align="center">

**Territorial Pulse** — Datathon 2026

**Dami Sara** · Ingénierie des données &nbsp;|&nbsp; **Korchi Alaa** · Moteur d'analyse &nbsp;|&nbsp; **Korchi Israe** · Backend & frontend

[`docs/api_contract.md`](docs/api_contract.md) · [`docs/data_sources.md`](docs/data_sources.md) · [`docs/rapport_data_engineering.md`](docs/rapport_data_engineering.md)

<sub>Sources : HCP (RGPH 2024, CEE 2024) · Observatoire du Tourisme · NOAA/NASA VIIRS via Google Earth Engine · geoBoundaries · © contributeurs OpenStreetMap (ODbL)</sub>

</div>