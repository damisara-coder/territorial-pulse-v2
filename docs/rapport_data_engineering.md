# Rapport du périmètre Data Engineering — Territorial Pulse

**Projet :** Territorial Pulse, baromètre de l'économie territoriale au Maroc
**Périmètre :** Personne 1 — Data Engineering
**Région du MVP :** Tanger-Tétouan-Al Hoceïma, 8 préfectures et provinces
**Période de réalisation :** 30 novembre – 1er décembre 2026
**Dépôt :** `damisara-coder/territorial-pulse-v2`, branche `feature/data-pipeline`

---

## 1. Résumé exécutif

L'objectif était de remplacer les données fictives du prototype par des **données réelles, traçables et reproductibles**, issues de sources publiques officielles.

### Ce qui a été livré

| | |
|---|---|
| Commits | 16 |
| Fichiers versionnés | 50 |
| Code Python | ~3 485 lignes |
| Documentation | ~1 486 lignes |
| Sources vérifiées | 13 explorées, 5 retenues, 7 écartées, 1 en attente |
| Jeux de données inventoriés | 29 sur le portail RGPH, un par un |
| Contrôles qualité automatiques | 8, tous au vert |

### Taux de remplissage réel

**33 cellules sur 40, soit 82 %** du dataset principal.

| Indicateur | Couverture | Millésime | Statut |
|---|---|---|---|
| `population` | 8/8 | 2024 | ✅ complet |
| `unemployment_rate` | 8/8 | 2024 | ✅ complet |
| `establishment_count` | 8/8 | 2024 | ✅ complet |
| `tourism_activity` | 1/8 | 2019 | ⚠️ partiel, assumé |
| `night_lights` | 8/8 | 2023 | ✅ complet, via Google Earth Engine |

Un second jeu, séparé, alimente le crash-test géopolitique : **2 indicateurs d'exposition sur 8/8 territoires**.

### Le principe qui a guidé tout le travail

> Une donnée manquante assumée vaut mieux qu'une estimation silencieuse.

Aucune valeur n'a été inventée, interpolée ou estimée. Chaque cellule vide est documentée avec sa raison. Chaque valeur présente est traçable jusqu'à son fichier source, avec son URL, sa date de téléchargement et son empreinte cryptographique.

---

## 2. Périmètre et règles de travail

### Répartition de l'équipe

| Personne | Périmètre | Dossiers |
|---|---|---|
| **Personne 1 (moi)** | Collecte, nettoyage, contrôle qualité, contrat de données | `data/`, `data_pipeline/`, `docs/` |
| Personne 2 | Backend / API | `backend/` |
| Personne 3 | Frontend / Analytics | `frontend/`, `analytics/` |

Les dossiers des coéquipières ont été créés **vides**, avec un fichier `.gitkeep` — Git ne versionne que des fichiers, jamais des dossiers vides.

### Les huit règles non négociables

Ces règles ont été fixées au départ et appliquées sans exception. Elles reviennent tout au long de ce rapport.

1. **Aucune valeur inventée.** Donnée introuvable → champ vide, lacune documentée.
2. **Toute valeur est traçable** : source, URL, date de téléchargement, période, niveau géographique, fichier d'origine.
3. **Aucun contournement de protection.** Si un site bloque, on demande un dépôt manuel.
4. **Pas de scraping agressif** : délais entre requêtes, cache local, `robots.txt` respecté.
5. **Aucune suppression silencieuse.** Doublons, manquants et aberrants sont signalés.
6. **Aucun secret ni gros fichier brut dans Git.**
7. **Les données de test restent séparées** et clairement marquées fictives.
8. **Les données alternatives sont des signaux indirects** dont les limites sont écrites.

---

## 3. Architecture du dépôt — chaque fichier expliqué

```
territorial-pulse-v2/
├── data/
│   ├── raw/          Fichiers sources bruts — NON versionnés
│   ├── processed/    Livrables du pipeline — versionnés
│   └── mock/         Données FICTIVES de test — versionnées, marquées
├── data_pipeline/    Le code (périmètre Personne 1)
├── backend/          Personne 2 — vide
├── frontend/         Personne 3 — vide
├── analytics/        Personne 3 — vide
└── docs/             Contrat de données et registre des sources
```

### 3.1 Fichiers de configuration à la racine

#### `.gitignore` — 134 lignes

Empêche Git de versionner trois catégories : les artefacts Python, les secrets (`.env`), et les fichiers bruts volumineux.

Le point subtil : il ignore le **contenu** de `data/raw/` mais conserve par exception le `.gitkeep`, le `MANIFEST.md` et **les fiches de provenance**. Ces fiches pèsent moins de 3 Ko au total et constituent la preuve de traçabilité exigée par la règle 2 — sans elles, la traçabilité n'existerait que sur une seule machine.

#### `.gitattributes` — 38 lignes

Ajouté après avoir constaté que Git voulait convertir les fins de ligne en `CRLF` sous Windows, alors que le contrat impose `LF`.

**Pourquoi c'est important :** sans ce fichier, le CSV produit sous Windows et celui produit sous macOS auraient des octets différents pour des données identiques. Résultat : des diffs illisibles dans Git et un contrat violé.

#### `.env.example` — 41 lignes

Documente les variables d'environnement attendues **sans contenir aucune valeur réelle**. C'est ce fichier qui est versionné ; le `.env` réel ne l'est jamais.

Il contient notamment le délai minimum entre requêtes HTTP et le `User-Agent` générique. Une note explicite y figure : le pipeline ne demande jamais de mot de passe, seulement un jeton temporaire.

#### `README.md` — 230 lignes

Point d'entrée de l'équipe : périmètres, structure, livrables, commandes, état d'avancement, et les trois avertissements d'affichage que le frontend doit respecter.

### 3.2 Documentation — `docs/`

#### `docs/api_contract.md` — 502 lignes

**Le fichier le plus important du périmètre.** C'est la source de vérité unique sur le format d'échange entre les trois parties du projet.

Il contient :

- la table de référence des 8 territoires avec leurs identifiants stables ;
- le dictionnaire des indicateurs : unité, type, domaine valide, niveau géographique ;
- les **avertissements d'interprétation** de chaque indicateur ;
- le schéma JSON complet et les 20 colonnes du CSV, dans l'ordre ;
- le schéma du rapport qualité, y compris le bloc `display_guidance` ;
- le jeu séparé des expositions ;
- le **journal des versions**, de la v0.1.0 à la v0.3.0, avec le motif de chaque changement ;
- les quatre décisions structurantes et leur justification.

Une règle de gouvernance y figure en tête : tout changement de nom de champ ou de structure est **annoncé avant d'être appliqué**. Cette règle a été tenue — aucun nom de champ n'a changé depuis le gel initial, ce qui signifie que le travail des coéquipières n'a jamais été invalidé.

#### `docs/data_sources.md` — 668 lignes

Le registre de traçabilité. Chaque source y a une fiche : organisme, URL, date de vérification, format, niveau géographique, licence, limites.

Il contient aussi le **journal des téléchargements** (une ligne par fichier déposé, avec son empreinte) et surtout le compte rendu des sources **écartées**, avec la raison précise. C'est cette partie qui a le plus de valeur pour un rapport académique : elle montre le travail d'enquête, pas seulement le résultat.

#### `data/raw/MANIFEST.md` — 49 lignes

Convention de nommage des fichiers bruts et procédure de dépôt manuel.

Le principe qu'il pose : **un fichier déposé dans `data/raw/` est immuable**. On ne le corrige jamais, on ne le renomme jamais, on ne l'ouvre jamais dans Excel. Toute transformation se fait par code, en sortie. C'est ce qui rend le pipeline reproductible.

#### `data/mock/README.md` — 37 lignes

Marquage explicite des données fictives et règles associées (règle 7).

---

## 4. Le pipeline — chaque module expliqué

### 4.1 `data_pipeline/config.py` — 605 lignes

**Toutes les constantes du projet vivent ici.** Aucune chaîne de caractères « magique » n'apparaît ailleurs dans le code : si un libellé change chez le HCP, on le corrige à un seul endroit.

Contenu principal :

- les 8 territoires, avec notre nom d'affichage **et** le libellé exact du HCP ;
- l'ordre des indicateurs, leurs types et leurs domaines de validité ;
- le catalogue des sources ;
- la définition des extractions, pilotée par données plutôt que codée en dur ;
- l'inventaire des six canaux d'exposition.

#### La fonction `normalize()` — le cœur discret du système

Cette fonction réduit un nom de territoire à une clé de rapprochement stable. Elle existe parce que **le HCP et nous n'écrivons pas les noms de la même façon** : le HCP écrit « Al Hoceima » sans tréma, nous écrivons « Al Hoceïma ». Un rapprochement naïf perdrait des lignes en silence, ce que la règle 5 interdit.

Sa première version traitait une liste de caractères à remplacer. Elle a échoué sur un nom venu de geoBoundaries : `"Prefecture de M'diq-Fnideq   "`, qui cumulait **des espaces en fin de chaîne et une troisième variante Unicode d'apostrophe**, différente de `'` et de `'`.

La logique a donc été **inversée** : au lieu d'énumérer les caractères à retirer — bataille perdue d'avance — elle ne garde que les lettres et les chiffres et remplace tout le reste. Le taux d'appariement est passé de 6/8 à 8/8, et ce correctif protège aussi l'appariement côté HCP, qui ne marchait que par chance.

### 4.2 `data_pipeline/fetcher.py` — 255 lignes

Le client HTTP. Il porte deux règles du projet :

- **Règle 4** — un délai minimum sépare deux appels réseau, et tout ce qui a déjà été téléchargé est servi depuis un cache local. Relancer le pipeline ne sollicite donc pas le serveur.
- **Règle 2** — chaque fichier déposé est accompagné d'une fiche JSON : URL, paramètres exacts de la requête, date, taille, et **deux empreintes SHA-256**.

#### Pourquoi deux empreintes

Un test de reproductibilité a montré que le portail du HCP renvoie **toujours les mêmes lignes, mais dans un ordre différent**. L'empreinte du fichier change donc à chaque téléchargement alors que les données sont identiques.

Le pipeline calcule donc aussi une **empreinte canonique**, sur les lignes triées. C'est elle qui permet de vérifier qu'une source n'a pas bougé, sans fausse alerte.

#### Le garde-fou d'authentification

Si un serveur redirige vers une page de connexion, le téléchargement **échoue bruyamment** au lieu de tenter quoi que ce soit. C'est la règle 3 inscrite dans le code.

### 4.3 `data_pipeline/geo.py` — 180 lignes

Lecture de GeoTIFF et agrégation zonale, **sans `rasterio` ni GDAL**.

#### Pourquoi sans rasterio

Sur la machine de développement, une **stratégie de contrôle d'application Windows** (WDAC / AppLocker) refuse de charger les DLL de `rasterio`. Ce n'est pas un défaut d'installation, et une protection système ne se désactive pas pour faire passer un projet.

Le GeoTIFF est donc lu avec `tifffile`, qui est du Python pur appuyé sur `numpy` et `imagecodecs`, et les masques sont construits avec `shapely`. Les deux se chargent sans problème.

#### L'avantage inattendu

`tifffile.imread(selection=...)` ne décode que les tuiles nécessaires. Le composite VIIRS mondial fait **86 400 × 33 600 pixels**, soit environ 2,9 milliards de valeurs — il ne tiendrait jamais en mémoire. Le pipeline n'en lit qu'une fenêtre d'environ 600 × 600 pixels autour du périmètre.

#### La méthode d'agrégation

Un pixel compte entièrement ou pas du tout, selon la position de son **centre** dans le polygone. C'est la convention la plus courante, et surtout la seule qu'on puisse expliquer en une phrase dans un rapport. La fonction renvoie aussi le **nombre de pixels retenus** : une moyenne calculée sur trop peu de pixels n'est pas fiable, et le contrôle qualité doit pouvoir le signaler.

### 4.4 Les scripts d'extraction

#### `scripts/extract_rgph.py` — 140 lignes

Récupère les trois jeux du portail RGPH 2024 : population, chômage, établissements.

C'est ici que se joue le problème technique principal du projet, détaillé en section 9.1.

#### `scripts/extract_boundaries.py` — 120 lignes

Récupère les limites administratives des 8 provinces depuis geoBoundaries, filtre les 75 entités du Maroc pour ne garder que les 8 du périmètre, et inscrit notre identifiant stable dans les propriétés de chaque polygone.

#### `scripts/extract_tourism.py` — 156 lignes

Récupère les nuitées depuis data.gov.ma. Produit très peu de données — une seule des huit entités figure dans la source — et c'est normal. Le script le dit explicitement et liste les territoires absents.

#### `scripts/extract_viirs.py` — 363 lignes

Agrégation zonale des lumières nocturnes. Le script le plus défensif du lot, parce qu'il manipule un fichier de plusieurs centaines de méga-octets qu'on ne veut pas télécharger deux fois.

Il gère : la décompression automatique des `.tif.gz`, une **validation complète avant tout calcul** (lisibilité TIFF, tags de géoréférencement, résolution de 15 secondes d'arc, couverture effective du périmètre, tuilage), et une option `--verifier` qui contrôle sans rien calculer.

Si le fichier est absent, il affiche la marche à suivre exacte plutôt qu'un message d'erreur.

#### `scripts/extract_exposure.py` — 278 lignes

Calcule les expositions aux chocs extérieurs pour le crash-test géopolitique. Détaillé en section 7.

#### `scripts/transform.py` — 310 lignes

Transforme les fichiers bruts en livrables conformes au contrat.

L'extraction est **générique** : elle est pilotée par la configuration et ne connaît aucune spécificité de source. Ajouter un indicateur issu du même portail ne demande donc pas une ligne de code supplémentaire ici.

#### `scripts/quality_report.py` — 555 lignes

Le contrôle qualité. Détaillé en section 6.

#### `scripts/make_mock.py` — 128 lignes

Génère les données fictives de `data/mock/`, à graine fixe pour que deux exécutions donnent le même résultat et n'introduisent aucun diff parasite dans Git.

**Un détail volontaire :** un trou a été laissé dans les données fictives (`tourism_activity` vide pour TNG-04). Ce n'est pas un oubli — c'est pour que le frontend soit obligé de gérer le cas « valeur absente » dès le premier jour, plutôt que de le découvrir pendant la démonstration.

#### `scripts/run_pipeline.py` — 76 lignes

L'orchestrateur. Lance les étapes dans l'ordre, avec une option `--sans-reseau` qui rejoue la transformation sans solliciter aucun serveur.

Il se dégrade proprement : sans les bibliothèques géospatiales, l'étape VIIRS est sautée avec un message clair au lieu de planter.

Le code de sortie vaut `0` si les huit contrôles passent, `1` sinon — utilisable tel quel dans une intégration continue.

### 4.5 Les tests

#### `tests/test_geo.py` — 171 lignes

Vérifie l'agrégation zonale sur des rasters synthétiques dont **chaque valeur est connue par construction** : lecture de fenêtre, moyenne sur raster constant, moyenne sur deux moitiés de valeurs différentes, exclusion des pixels `nodata`, et chargement des 8 limites réelles.

#### `tests/test_viirs.py` — 145 lignes

Test de bout en bout : fabrique un raster synthétique, le compresse comme le fait la source, et vérifie toute la chaîne — décompression, validation, découpage par polygone, écriture.

Le raster de test porte un **dégradé d'ouest en est**. C'est délibéré : si le découpage par polygone était cassé, toutes les provinces sortiraient avec la même moyenne. Le test vérifie donc explicitement qu'elles obtiennent des valeurs différentes.

**Sécurité des données :** les deux tests détournent le dossier `data/raw/` vers un dossier temporaire le temps de leur exécution. Aucun fichier fabriqué ne peut atteindre `data/raw/` ni `data/processed/` — vérifié après coup.

**Ces tests ont servi :** ils ont révélé deux bugs réels, un affichage de chemin qui échouait hors du projet et une lecture de tags après fermeture du fichier.

---

## 5. Les sources — enquête complète

### 5.1 Sources retenues

| `source_id` | Organisme | Indicateurs | Accès |
|---|---|---|---|
| `HCP-RGPH-2024-POP` | Haut-Commissariat au Plan | `population` | Libre |
| `HCP-RGPH-2024-ACT` | HCP | `unemployment_rate` | Libre |
| `HCP-CEE-2024` | HCP | `establishment_count`, expositions | Libre |
| `DATAGOV-NUITEES-DEST` | data.gov.ma | `tourism_activity` | Libre, ODbL |
| `GEOBOUNDARIES-MAR-ADM2` | geoBoundaries | Limites administratives | Libre, ODbL |
| `VIIRS-GEE-V22` | Google Earth Engine / NOAA | `night_lights` | Compte gratuit, recherche et enseignement |

### 5.2 La découverte structurante

Le portail des résultats du RGPH 2024 (`resultats2024.rgphapps.ma`) s'est révélé être un **tableau de bord Apache Superset public, sans authentification**, avec export de données natif et 29 jeux de données.

Sa colonne `Zone` est hiérarchique : `Région -> Province -> Commune`. Le niveau d'une ligne se déduit du nombre de flèches. C'est la clé de lecture de tout le pipeline.

**Deux hypothèses du contrat initial se sont révélées fausses, dans le bon sens :**

1. Le chômage était supposé indisponible par province, parce que l'enquête emploi est un sondage régional. C'est vrai pour l'enquête — mais **le recensement mesure aussi le chômage**, et lui descend jusqu'à la commune.
2. Le comptage d'établissements était supposé dater de 2019. En réalité la Cartographie des Établissements Économiques est de **2024**, donc alignée sur le recensement.

### 5.3 Sources écartées, avec la raison

| Source | Raison de l'écart |
|---|---|
| Observatoire du Tourisme — rapports PDF | **Compte requis.** Chaque fiche affiche « Prix de l'unité : GRATUITE » puis « Veuillez vous connecter gratuitement pour télécharger ». Vérifié sur deux publications. |
| Observatoire du Tourisme — tableau de bord | « Débloquer un accès aux Statistiques Exclusives » — compte requis |
| `www.tourisme.gov.ma` | **HTTP 525**, échec de négociation TLS |
| `bds-tanger.hcp.ma` (base régionale HCP) | **Injoignable**, vérifié deux fois. Le DNS résout (`194.204.215.32`) mais la connexion expire sur les ports 80 et 443. C'était la piste la plus prometteuse : elle aurait donné la maille provinciale pour le tourisme. |
| API Overpass (OpenStreetMap) | Son `robots.txt` contient `Disallow: /api/` pour tous les agents. La règle 4 impose de le respecter, **même quand ça gêne**. |
| Google Earth Engine | Compte et projet Cloud requis |
| data.gov.ma — autres jeux tourisme | Millésimes 2010-2020, niveau principalement national |

### 5.4 Une erreur que j'ai commise et corrigée

À l'étape d'exploration, j'avais conclu que les rapports PDF de l'Observatoire du Tourisme étaient « publics et archivés ». **C'était faux.** J'avais lu la liste des publications sans jamais ouvrir une seule fiche.

L'erreur a été détectée à l'étape d'intégration, corrigée dans le registre des sources, et consignée dans le message de commit. Elle est mentionnée ici parce qu'elle illustre une leçon utile : **lire un index ne remplace pas ouvrir un document**.

---

## 6. Les données produites

### 6.1 Le dataset principal

**`data/processed/territorial_data.csv`** et **`.json`**

| id | Territoire | Chômage | Population | Établissements | Tourisme |
|---|---|---|---|---|---|
| TNG-01 | Tanger-Assilah | 15,3 % | 1 487 236 | 57 771 | 1 451 707 |
| TNG-02 | M'diq-Fnideq | 29,0 % | 252 283 | 9 719 | — |
| TNG-03 | Tétouan | 23,3 % | 607 887 | 19 907 | — |
| TNG-04 | Fahs-Anjra | 15,8 % | 99 401 | 1 725 | — |
| TNG-05 | Larache | 20,7 % | 508 287 | 14 892 | — |
| TNG-06 | Ouezzane | 29,6 % | 272 113 | 5 433 | — |
| TNG-07 | Chefchaouen | 16,6 % | 411 977 | 6 248 | — |
| TNG-08 | Al Hoceïma | 24,6 % | 369 471 | 8 958 | — |
| | **Région** | **19,6 %** | **4 008 655** | **124 653** | |

### 6.2 Les autres livrables

| Fichier | Contenu |
|---|---|
| `data_quality_report.json` | Couverture, lacunes, doublons, aberrants, 8 contrôles, consignes d'affichage |
| `sources_catalog.json` | Résolution `source_id` → URL, date, période, fichier d'origine, empreintes |
| `exposure_data.csv` / `.json` | Expositions pour le crash-test |
| `data/mock/*` | Données fictives conformes au contrat |

---

## 7. Les expositions pour le crash-test géopolitique

Un module d'analyse propose de mesurer non seulement la **santé** des territoires mais aussi leur **immunité** aux chocs extérieurs, via six canaux d'exposition.

### 7.1 Le résultat de la vérification

Les 29 jeux du portail ont été inventoriés un par un. **Un seul canal sur six est calibrable au niveau provincial.**

| Canal | Statut | Constat |
|---|---|---|
| Demande européenne | ✅ | Emploi par secteur et par taille d'établissement, par province |
| Tourisme européen | ❌ | Nuitées par destination seulement, 1 territoire sur 8 |
| Transferts des MRE | ❌ | **Aucun indicateur de migration** dans les 29 jeux |
| Économie frontalière | ❌ | Aucune statistique publique sur le passage de Bab Sebta |
| Investissement public | ❌ | Budgets non ventilés par province |
| Crédit bancaire | ❌ | Régional au mieux — une valeur unique ne différencie aucune province |

Les cinq canaux non couverts **restent vides volontairement**. Les remplir avec des valeurs plausibles leur donnerait l'apparence de mesures officielles. Ils relèvent des hypothèses explicites de l'analyste, pas de la couche données.

### 7.2 L'hypothèse du cadrage est confirmée

Le document de cadrage avançait que les moteurs économiques de la région sont **aussi les plus exposés**, parce qu'ils sont branchés sur l'Europe, et demandait de le vérifier.

| Territoire | Emploi industriel | Emploi en établissements 200+ |
|---|---|---|
| **Fahs-Anjra** | **85,1 %** | **80,3 %** |
| Tanger-Assilah | 54,2 % | 40,0 % |
| Larache | 31,6 % | 25,2 % |
| Tétouan | 27,0 % | 12,8 % |
| Ouezzane | 19,0 % | 0,0 % |
| Al Hoceïma | 13,2 % | 0,0 % |
| M'diq-Fnideq | 11,9 % | 4,6 % |
| Chefchaouen | 11,7 % | 0,0 % |

Fahs-Anjra, c'est Tanger Med : quatre emplois sur cinq dépendent de l'industrie, et quatre sur cinq sont dans des établissements de plus de 200 salariés. Aucun amortisseur si la demande européenne ralentit.

**Contrôle :** la somme de l'emploi permanent des 8 provinces égale exactement le total régional publié, 501 547.

### 7.3 Trois précautions à reprendre dans le rapport

1. **Ce sont des proxies, pas des mesures d'exposition.** Le recensement économique ne dit pas si un établissement exporte. Une forte part d'emploi industriel rend une province *probablement* plus sensible ; elle ne le démontre pas.
2. **Les valeurs ne sont pas normalisées.** Le min-max évoqué dans le cadrage est un choix de modèle : calculé dans la couche données, il changerait de résultat si un territoire était ajouté.
3. **`0.0` est une valeur mesurée, pas une absence.** Trois provinces n'ont réellement aucun emploi en établissement de 200 salariés et plus.

---

## 8. Le contrôle qualité

### 8.1 Les huit contrôles automatiques

| Code | Vérification | Résultat |
|---|---|---|
| C01 | Clé (territory_id, year) unique | ✅ |
| C02 | Les 8 territoires de la région sont présents | ✅ |
| C03 | Mêmes clés d'indicateurs partout | ✅ |
| C04 | Types conformes au dictionnaire | ✅ |
| C05 | Domaines de valeurs respectés | ✅ |
| C06 | Toute valeur non nulle a une source et une année | ✅ |
| C07 | CSV et JSON strictement cohérents | ✅ |
| C08 | Aucune donnée fictive hors de `data/mock/` | ✅ |

### 8.2 Les contrôles de cohérence — la meilleure preuve disponible

Le rapport confronte les valeurs provinciales au chiffre régional publié **par la même source**. Deux formes de contrôle, selon la nature de l'indicateur.

**Indicateurs additifs** — la somme des 8 provinces doit égaler le total régional :

| Indicateur | Somme des provinces | Total régional | Écart |
|---|---|---|---|
| `population` | 4 008 655 | 4 008 655 | **0** |
| `establishment_count` | 124 653 | 124 653 | **0** |
| Emploi permanent | 501 547 | 501 547 | **0** |

**Indicateur non additif** — un taux ne se somme pas. On vérifie que la valeur régionale est encadrée par les valeurs provinciales, propriété obligatoire d'une moyenne pondérée :

| Indicateur | Min provincial | Valeur régionale | Max provincial |
|---|---|---|---|
| `unemployment_rate` | 15,3 % | **19,6 %** | 29,6 % |

Ces contrôles valident à la fois le rapprochement des noms et le filtrage par niveau géographique. C'est ce qui permet d'affirmer que l'extraction est correcte, et pas seulement qu'elle s'exécute sans erreur.

### 8.3 Le bloc `display_guidance`

Le rapport qualité contient un bloc lisible par le code, une entrée par indicateur, qui dit à l'interface ce qu'elle doit afficher :

| Champ | Rôle |
|---|---|
| `coverage` | Combien de territoires sont renseignés |
| `years_present` | Les millésimes réellement présents |
| `blank_means` | Rappel : une case vide signifie « non mesuré », jamais « zéro » |
| `show_year_required` | `true` quand le millésime diffère de l'année de référence |
| `partial_coverage` | `true` quand la carte doit distinguer « non mesuré » de « faible » |
| `notes` | Précautions d'interprétation |

**Il est recalculé à chaque exécution.** Si la couverture s'améliore ou si les millésimes s'alignent, les consignes se réduisent d'elles-mêmes. Une consigne écrite à la main dans un README devient fausse avec le temps ; celle-ci ne peut pas.

---

## 9. Obstacles rencontrés et déontologie

Six situations où le pipeline s'est arrêté plutôt que de forcer le passage. C'est la partie du travail qui a demandé le plus de jugement.

### 9.1 La troncature à 10 000 lignes — le problème principal

Les tableaux du portail RGPH sont configurés avec une limite de 10 000 lignes. Sans filtre, le niveau communal sature ce quota et les provinces de la région disparaissent de l'export. Pour le tableau du chômage, **aucune** des 8 provinces n'y figurait.

**Trois approches essayées, deux écartées :**

1. **Relever la limite par paramètre d'URL** — ⛔ écarté. Dépasser une limite configurée par le site est une manipulation de paramètres.
2. **Passer le filtre natif du tableau de bord en GET** — ⛔ testé, **sans effet**. Les trois exports sont revenus octet pour octet identiques : l'endpoint d'export ignore ce paramètre. Un garde-fou avait été ajouté au code, qui a détecté le cas ; sans lui, j'aurais pu croire le filtre appliqué et publier des données incomplètes sans le savoir.
3. **Requête POST sur l'endpoint du tableau de bord** — ✅ retenu, **sur autorisation explicite**.

**La version retenue a été réécrite pour répondre au motif du premier refus.** Ma première tentative envoyait une expression SQL — le `COALESCE` qui fabrique la colonne `Zone`. Cette forme ressemble à une injection, même avec une intention légitime. La version finale n'utilise que des **noms de colonnes et des filtres d'égalité**, et demande volontairement **moins** que le tableau de bord lui-même : une seule région, aucune commune, un seul indicateur.

**Effet mesuré :** le volume téléchargé est passé de **2,3 Mo à 2,6 Ko**, soit environ mille fois moins de charge sur le serveur du HCP. Chaque fichier brut fait désormais neuf lignes — relisible d'un coup d'œil, ce qui rend l'extraction auditable à la main.

### 9.2 L'API Overpass écartée pour une raison gênante

L'API Overpass répond parfaitement. Mais son `robots.txt` contient `Disallow: /api/` pour tous les agents. La règle 4 impose de respecter `robots.txt` — l'interroger automatiquement serait contradictoire avec nos propres règles.

Elle a donc été écartée, et l'alternative propre (extraits Geofabrik, conçus pour le téléchargement en masse) a été documentée.

### 9.3 Les comptes : VIIRS et l'Observatoire du Tourisme

Les deux sources exigent un compte. **Le pipeline ne crée aucun compte et ne manipule aucun mot de passe.**

Pour VIIRS, deux voies sont prévues : le dépôt manuel du fichier, qui ne fait exister aucun secret nulle part, ou un jeton d'accès temporaire dans `.env`. Un mot de passe stocké dans un fichier finit par fuiter ; un jeton expire de lui-même.

### 9.4 Le blocage système sur rasterio

Une stratégie de contrôle d'application Windows refuse de charger les DLL de `rasterio`. Ce n'est pas contournable, et ça ne doit pas l'être : c'est une protection système.

La solution a été de changer d'outil, pas de désactiver la protection.

---

## 10. Pièges techniques rencontrés

Ces cas sont consignés parce qu'ils se reposeront sur une autre machine ou un autre jeu de données.

| Piège | Conséquence si non traité | Traitement |
|---|---|---|
| **Orthographes divergentes** — « Al Hoceima » vs « Al Hoceïma », « Tangier » vs « Tanger » | Lignes perdues en silence | Rapprochement par clé normalisée |
| **Troisième variante Unicode d'apostrophe** dans `"M'diq-Fnideq   "`, plus des espaces en fin de chaîne | 2 territoires sur 8 non appariés | Inversion de la logique de normalisation |
| **Empreinte SHA-256 instable** : mêmes lignes, ordre différent | Fausse alerte « source modifiée » | Empreinte canonique sur lignes triées |
| **Deux populations officielles** : municipale 36 490 591 vs légale 36 828 330 | Dataset incohérent | Choix explicite, documenté |
| **Chômage du recensement ≠ chômage de l'EMO** : 19,6 % vs 10,5 % national | Comparaison trompeuse | Avertissement répété à trois endroits |
| **Fins de ligne CRLF sous Windows** | Diffs illisibles, contrat violé | `.gitattributes` |
| **Totaux arrondis avant sommation** | Faux écart de 4 emplois | Somme sur les valeurs exactes |
| **Tags TIFF lus après fermeture du fichier** | Avertissement, puis panne future | Lecture dans le bloc `with` |

---

## 11. Décisions structurantes

Quatre décisions ont été prises explicitement, consignées dans le journal du contrat avec leur motif.

| # | Question | Décision | Motif |
|---|---|---|---|
| **Q1** | Population municipale ou légale ? | **Municipale** | Confirmée province par province dans le même tableau que les autres indicateurs, donc cohérente avec eux |
| **Q2** | Quel type d'établissement ? | **À but lucratif seuls** | Mesure l'activité marchande ; les services publics reflètent l'implantation administrative |
| **Q3** | Garder VIIRS comme source alternative ? | **Oui** | Seul indicateur qui garantira une valeur pour les 8 territoires |
| **Q4** | Garder le tourisme malgré 1/8 et 2019 ? | **Oui** | Documente une réalité de la donnée territoriale marocaine, à condition d'être lu comme tel |

### Le cas du tourisme en détail

Le fichier source couvre 2012-2020. **2020 est l'année de la pandémie** : les nuitées de Tanger-Assilah y tombent de 1 451 707 à 414 361, soit **−71 %**. Publier ce chiffre comme « activité touristique » à côté d'indicateurs 2024 aurait raconté une histoire fausse sur l'économie du territoire.

**2019 a donc été retenu**, au prix d'un décalage de cinq ans avec le reste du dataset. Ce décalage est **visible** dans la colonne `yr_tourism_activity`, pas masqué.

---

## 12. Limites connues

Elles sont listées ici sans atténuation, parce qu'un jury les trouvera de toute façon.

| Limite | Portée |
|---|---|
| `night_lights` est une **densité** | Radiance moyenne par unité de surface, pas une quantité. Corrèle à +0,45 avec la population, contre +0,88 pour le total. À présenter comme une intensité d'urbanisation. |
| `tourism_activity` à 1/8 et en 2019 | Un seul territoire renseigné, avec cinq ans de décalage. |
| `admin_code` vaut `null` | Le portail identifie les zones par un chemin textuel, pas par un code officiel. |
| Limites administratives de 2017 | Issues d'OpenStreetMap, elles peuvent différer à la marge des limites officielles du HCP (2024). La radiance agrégée près d'une frontière provinciale est donc approximative. |
| Expositions = proxies | Le recensement ne dit pas si un établissement exporte. |
| 5 canaux d'exposition sur 6 non couverts | Relèvent des hypothèses de l'analyste. |
| Périmètre EHTC pour le tourisme | Exclut locations entre particuliers et hébergement informel, donc sous-estime les zones rurales. |

---

## 13. Ce qui reste à faire

Une seule lacune subsiste, et elle ne dépend pas de nous.

1. **Retenter `bds-tanger.hcp.ma`.** C'est la seule piste qui donnerait le tourisme à la maille provinciale, et peut-être un ou deux canaux d'exposition supplémentaires. Le serveur est injoignable depuis le début du projet — le DNS résout, la connexion expire. Ça ressemble à une panne, pas à une fermeture.
2. **Rafraîchir la radiance nocturne** quand un millésime plus récent que 2023 sera publié. Il suffit de changer l'année dans le script Earth Engine et de relancer : trois minutes.
3. **Étendre aux autres régions** une fois le MVP validé. L'architecture le permet : changer la région dans la configuration suffit, tout le reste est générique.

> **Et une piste d'amélioration, pas une lacune.** `night_lights` est aujourd'hui une
> radiance *moyenne*, donc une densité. Ajouter le *total* (moyenne × pixels) donnerait
> une lecture en masse économique, bien mieux corrélée à la population (+0,88 contre
> +0,45). Le nombre de pixels est déjà conservé dans la fiche de provenance, donc le
> calcul ne demande aucun nouvel export — seulement un champ de plus au contrat, à
> annoncer avant d'être ajouté.

---

## 14. Comment rejouer le pipeline

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r data_pipeline/requirements.txt

# Tout : téléchargement, transformation, contrôle qualité
python -m data_pipeline.scripts.run_pipeline

# Rejouer sans toucher au réseau, à partir de data/raw/
python -m data_pipeline.scripts.run_pipeline --sans-reseau

# Tests
python -m data_pipeline.tests.test_geo
python -m data_pipeline.tests.test_viirs
```

Les trois doivent sortir en code `0`.

---

## 15. Historique des commits

| Commit | Contenu |
|---|---|
| `0867566` | Initialisation du dépôt, structure, contrat de données gelé |
| `34f21a9` | Vérification des sources réelles, registre de traçabilité |
| `6af2ed4` | Pipeline reproductible, premières données réelles |
| `540355d` | Chômage débloqué par extraction filtrée |
| `c3edb34` | Chaîne VIIRS complète et testée, limites administratives |
| `c04383b` | Validation du composite VIIRS, test de bout en bout |
| `e6ce3c2` | Tourisme intégré, couverture 1/8 assumée |
| `a27c070` | Consignes d'affichage lisibles par le code |
| `7fa0f0c` | Exclusion du brouillon de pull request |
| `2fe7112` | Expositions aux chocs extérieurs |
| `0404c3c` | Rapport complet du périmètre |
| `670eb76` | Correction de l'URL d'inscription EOG, qui renvoyait 404 |
| `df66e62` | Bascule de la radiance nocturne sur Google Earth Engine |
| `5bf4474` | Dégradation propre quand la lecture de raster est bloquée |
| `997804b` | Décision Q5 : abandon de `night_lights` pour le MVP |
| *(à venir)* | `night_lights` intégré, 8/8 — Q5 levée |

---

## 16. En une phrase

Un pipeline reproductible qui produit **33 cellules de données réelles sur 40**, dont chaque valeur est traçable jusqu'à son fichier source et chaque absence est expliquée — et qui s'est arrêté six fois plutôt que de forcer l'accès à une donnée.
