# Registre des sources de données — Territorial Pulse

**Périmètre :** Personne 1 (Data Engineering)
**Statut :** étape 1 terminée — sources explorées et triées
**Date de vérification :** 2026-11-30
**Méthode :** chaque URL ci-dessous a été ouverte ou interrogée le 2026-11-30. Les codes
HTTP et les chiffres cités sont ceux effectivement observés ce jour-là.

Ce fichier applique la **règle 2** : chaque valeur publiée dans
`data/processed/territorial_data.csv` doit être traçable jusqu'à une ligne de ce
registre. Une valeur sans ligne ici est un bug, pas une donnée.

**Aucune donnée n'a encore été téléchargée dans `data/raw/`** : l'étape 1 vérifie
l'existence et l'accessibilité des sources, elle ne collecte pas.

---

## 1. Tableau de synthèse

| Indicateur | Source retenue | Statut | Niveau géo. confirmé | Millésime |
|---|---|---|---|---|
| `population` | `HCP-RGPH-2024-POP` | ✅ `vérifiée` | **Province** (et commune) | 2024 |
| `unemployment_rate` | `HCP-RGPH-2024-ACT` | ✅ `vérifiée` | **Province** (et commune) | 2024 |
| `establishment_count` | `HCP-CEE-2024` | ✅ `vérifiée` | **Province** | 2024 |
| `tourism_activity` | `OBS-TOUR-TBN` | ⚠️ `vérifiée, partielle` | Destination, pas province | mensuel, cumulable |
| `night_lights` | `VIIRS-EOG-V22` | ⛔ `bloquée` | — | — |

**Trois indicateurs sur cinq sont sécurisés au niveau provincial, et en millésime 2024.**
C'est nettement mieux que ce que le contrat v0.1.0 anticipait. Les deux autres posent
chacun un problème distinct, détaillé en sections 4 et 5.

---

## 2. Comment lire ce registre

Chaque source confirmée reçoit un `source_id` court et stable, utilisé dans le champ
`sources` du contrat de données. Format : `ORGANISME-PRODUIT-ANNÉE`.

| Statut | Signification |
|---|---|
| `piste` | Source citée dans le plan, pas encore ouverte. |
| `vérifiée` | Page consultée, données confirmées existantes au bon niveau géographique. |
| `téléchargée` | Fichier déposé dans `data/raw/`, empreinte SHA-256 enregistrée. |
| `intégrée` | Données extraites et présentes dans `data/processed/`. |
| `écartée` | Source inutilisable — la raison est obligatoire. |
| `bloquée` | Accès conditionné à un compte ou à une autorisation — décision requise. |
| `manuelle` | Téléchargement automatique impossible — dépôt à la main requis. |

---

## 3. Sources officielles vérifiées — HCP

### 3.1 Le portail des résultats du RGPH 2024

C'est la découverte structurante de l'étape 1.

| | |
|---|---|
| **URL** | `https://resultats2024.rgphapps.ma/` |
| **Nature** | Tableau de bord Apache Superset, public |
| **Authentification** | **Aucune** — vérifié le 2026-11-30, HTTP 200 sans session |
| **API de métadonnées** | `GET /api/v1/dashboard/0fbd169b-19e1-4338-a344-e58bb9a02a4d/charts` → HTTP 200, 35 tableaux |
| **Export de données** | `GET /api/v1/chart/{slice_id}/data/?format=csv&type=full` → HTTP 200, `text/csv; charset=utf-8` |
| **`robots.txt`** | Non restrictif pour ces chemins |

**Structure des données.** Les tableaux sont en format long. Colonnes observées :
`Zone`, `Milieu`, `Sexe`, `Titre de l'indicateur`, `Valeur de l'indicateur`.

La colonne `Zone` est **hiérarchique**, avec ` -> ` comme séparateur :

```
Royaume du Maroc
Tanger-Tétouan-Al Hoceima
Tanger-Tétouan-Al Hoceima -> Tétouan
Tanger-Tétouan-Al Hoceima -> Tétouan -> <commune>
```

Le niveau d'une ligne se déduit du **nombre de ` -> `** : 0 = national, 1 = province,
2 = commune. C'est la clé de lecture du pipeline.

**Les 8 territoires de TTA sont confirmés**, vus dans l'arborescence du site :
Al Hoceima, Chefchaouen, Fahs-Anjra, Larache, Ouezzane, Tanger-Assilah, Tétouan,
M'diq-Fnideq.

> ⚠️ **Piège d'orthographe.** Le HCP écrit `Al Hoceima` (sans tréma) et
> `Tanger-Tétouan-Al Hoceima`. Notre contrat écrit `Al Hoceïma`. Le rapprochement
> entre les deux doit se faire sur une **clé normalisée** (minuscules, accents retirés,
> apostrophes et tirets uniformisés), jamais sur le nom affiché. Un `join` naïf
> perdrait silencieusement des lignes — exactement le genre de perte que la règle 5
> interdit.

> ⚠️ **Limite technique majeure : l'export est tronqué à 10 000 lignes.** Un export sans
> filtre renvoie 10 000 lignes exactement, dont seulement 19 au niveau provincial : les
> communes saturent le quota et les provinces de TTA tombent hors de la troncature.
> **Le pipeline doit donc filtrer par zone avant d'exporter**, en utilisant le filtre
> géographique du site. Une tentative de relever `row_limit` par paramètre d'URL a été
> volontairement abandonnée : c'est une manipulation de paramètres, et la règle 3
> l'interdit.

#### `HCP-RGPH-2024-POP` — Population

```yaml
source_id:            HCP-RGPH-2024-POP
statut:               vérifiée
organisme:            Haut-Commissariat au Plan (HCP)
indicateurs_fournis:  [population]
url_page:             https://resultats2024.rgphapps.ma/
slice_id:             807
datasource:           84__table
date_verification:    2026-11-30
periode_couverte:     2024
niveau_geographique:  national, régional, provincial, communal
format:               csv (export natif Superset)
methode_acces:        export CSV du site, filtré par zone
```

**Valeurs observées lors de la vérification** (contrôles de cohérence, à ne pas
recopier dans le dataset) : population municipale du Royaume = **36 490 591** ;
population municipale de Tanger-Tétouan-Al Hoceïma, filtre appliqué = **4 008 855**.

> ⚠️ **Décision à trancher : population municipale ou population légale ?**
> Ce sont **deux chiffres officiels différents**, tous deux issus du RGPH 2024.
> La page d'accueil du HCP affiche « Population légale selon RGPH 2024 :
> **36 828 330** », alors que le tableau du portail donne une population *municipale*
> de **36 490 591**. L'écart (environ 338 000 personnes) correspond à la population
> comptée à part. Il faut choisir **une** définition, l'appliquer aux 8 territoires,
> et l'écrire dans le contrat. Mélanger les deux produirait un dataset incohérent.
> **Non tranché à ce stade.**

#### `HCP-RGPH-2024-ACT` — Chômage et activité

```yaml
source_id:            HCP-RGPH-2024-ACT
statut:               vérifiée
organisme:            Haut-Commissariat au Plan (HCP)
indicateurs_fournis:  [unemployment_rate]
url_page:             https://resultats2024.rgphapps.ma/
slice_id:             666
datasource:           111__table
date_verification:    2026-11-30
periode_couverte:     2024
niveau_geographique:  national, régional, provincial, communal
format:               csv (export natif Superset)
```

Le jeu « Activité économique » contient **8 indicateurs**, dont deux nous intéressent :
`Taux de chômage (%)` et `Taux d'activité des 15 ans et plus (%)`.

> ✅ **La lacune anticipée au contrat v0.1.0 n'existe pas.** Le contrat prévoyait que le
> chômage ne serait disponible qu'au niveau régional, parce que l'enquête sur l'emploi
> est un sondage. C'est vrai pour l'enquête, mais **le recensement mesure aussi le
> chômage**, et lui descend jusqu'à la commune. Les 8 provinces sont donc couvrables.

> ⚠️ **Mais ce n'est pas le même chômage.** Deux mesures officielles coexistent et ne
> sont **pas comparables** :
> - **Chômage du recensement (RGPH 2024)** — déclaratif, photographie à une date, au
>   niveau communal. C'est celui que nous utilisons.
> - **Chômage de l'enquête sur la main-d'œuvre (EMO)** — définition du Bureau
>   international du travail, trimestriel, national et régional. Le HCP affiche
>   « taux de chômage strict **10,5 %**, T3/2026 » sur sa page d'accueil.
>
> Ces deux chiffres diffèrent par construction. L'interface ne doit **jamais** afficher
> le taux du recensement à côté du taux trimestriel de l'EMO sans dire lequel est
> lequel. À noter aussi : **l'ENE a été remplacée par l'EMO**, donc l'identifiant
> `HCP-ENE-2024` prévu au contrat v0.1.0 est périmé et ne doit pas être utilisé.

#### `HCP-CEE-2024` — Établissements économiques

```yaml
source_id:            HCP-CEE-2024
statut:               vérifiée
organisme:            Haut-Commissariat au Plan (HCP)
produit:              Cartographie des Établissements Économiques 2024 (CEE)
indicateurs_fournis:  [establishment_count]
url_page:             https://resultats2024.rgphapps.ma/
slice_id:             676   # "Nombre des établissement par type"
datasource:           86__table
autres_slices:        [671, 672, 673]
date_verification:    2026-11-30
periode_couverte:     2024
niveau_geographique:  national, régional, provincial
format:               csv (export natif Superset)
```

**Valeurs observées** (contrôles de cohérence) : établissements à but lucratif,
Royaume = **1 130 021** ; Casablanca-Settat = **254 018** ; établissements de services
publics, Royaume = **147 062**.

> ✅ **Meilleur que prévu.** Le contrat v0.1.0 redoutait un recensement économique
> ancien (2019), décalé des autres indicateurs. La CEE est en réalité **de 2024**, donc
> alignée sur le RGPH. Le risque de décalage temporel disparaît pour cet indicateur.

> ⚠️ **Choix de périmètre à faire.** Le tableau distingue plusieurs types
> d'établissements (à but lucratif, services publics, et autres). `establishment_count`
> doit préciser **quel type** il compte. Recommandation : les établissements à but
> lucratif seuls, car c'est la mesure d'activité économique marchande. À écrire dans le
> contrat quel qu'en soit le choix.

### 3.2 Site institutionnel du HCP

| | |
|---|---|
| **URL** | `https://www.hcp.ma/` |
| **Statut** | `vérifiée` — HTTP 200 le 2026-11-30 |
| **Usage** | Source de contexte et de méthodologie, pas d'extraction directe |

---

## 4. Tourisme — source partielle

```yaml
source_id:            OBS-TOUR-TBN
statut:               vérifiée, partielle
organisme:            Observatoire du Tourisme
url_page:             https://observatoiredutourisme.ma/publications/
produit:              "Tableau de Bord National" — rapports mensuels
date_verification:    2026-11-30
format:               pdf
niveau_geographique:  destination touristique (PAS la province)
periodicite:          mensuelle, en cumul depuis janvier
profondeur_archive:   7 pages de publications
```

**Ce qui marche :** les rapports mensuels sont publics et archivés. Le cumul de
décembre donne l'année complète.

**Trois limites, toutes structurantes :**

1. **Le tableau de bord interactif est verrouillé.** Le site propose « Débloquer un
   accès aux Statistiques Exclusives », ce qui suppose un compte. Les rapports PDF
   restent libres : c'est par eux qu'il faut passer. Aucun contournement (règle 3).
2. **La maille est la destination, pas la province.** L'Observatoire suit des
   destinations touristiques (Tanger, Tétouan, Marrakech…), pas les 8 entités
   administratives de TTA. Fahs-Anjra et Ouezzane n'ont aucune raison d'y figurer.
   **La lacune anticipée au contrat v0.1.0 est donc confirmée.**
3. **C'est du PDF.** L'extraction de tableaux depuis un PDF est fragile et devra être
   contrôlée valeur par valeur. C'est le seul indicateur qui ne vienne pas d'un CSV.

**Périmètre couvert :** uniquement les établissements d'hébergement touristique
**classés** (EHTC). Exclut les locations entre particuliers, les maisons d'hôtes non
classées et l'hébergement informel. Sous-estime structurellement les zones rurales.

> **Source écartée :** `https://www.tourisme.gov.ma/` renvoie **HTTP 525** (échec de
> négociation TLS) le 2026-11-30. Inutilisable en l'état.

---

## 5. Source alternative — la décision à prendre

L'exigence du projet est d'exploiter réellement **au moins une** source alternative.
La vérification a invalidé le premier choix.

### 5.1 `VIIRS-EOG-V22` — ⛔ bloquée par authentification

```yaml
source_id:            VIIRS-EOG-V22
statut:               bloquée
organisme:            Earth Observation Group, Colorado School of Mines
url_presentation:     https://eogdata.mines.edu/products/vnl/      # HTTP 200, libre
url_telechargement:   https://eogdata.mines.edu/nighttime_light/annual/v22/
date_verification:    2026-11-30
format:               GeoTIFF compressé en gzip, global, non tuilé
licence:              CC BY 4.0 selon la page EOG
```

**Le constat.** La page de présentation est libre, mais **tout l'arbre de
téléchargement redirige vers un portail d'authentification Keycloak**
(`eogauth.mines.edu`). Trois URL testées le 2026-11-30, toutes redirigées :
la racine `/nighttime_light/annual/`, le répertoire `/v21/`, et le fichier exact cité
dans la documentation d'EOG elle-même. Un compte est donc requis, alors que la page de
présentation ne le mentionne nulle part.

**Je n'ai pas créé de compte, et je ne le ferai pas.** Créer un compte au nom de
quelqu'un et saisir un mot de passe sort de ce que je dois faire à ta place. Si cette
source est retenue, **c'est toi qui crées le compte** sur `eogdata.mines.edu/register/`,
puis le pipeline utilise ton jeton via `.env` (règle 6 : jamais dans Git).

> ⚠️ **Conflit de licence à signaler.** La page EOG annonce **CC BY 4.0** ; la fiche
> Google Earth Engine du même produit annonce que les données « ne sont pas soumises au
> droit d'auteur » et sont du domaine public. Deux affirmations incompatibles pour le
> même jeu. En cas d'usage, citer EOG comme source — l'obligation la plus stricte des
> deux.

**Couverture temporelle non documentée.** La page EOG ne dit pas quelles années couvre
la v2.2. La fiche Earth Engine se contredit elle-même : sa description parle de 2022,
son champ de disponibilité annonce 2012-04-01 → 2025-01-01. À trancher sur pièce, une
fois l'accès obtenu.

### 5.2 Les trois options possibles

| Option | Compte requis | Effort | Ce que ça donne |
|---|---|---|---|
| **A. Compte EOG** | Oui, créé par toi | Faible une fois le compte créé | `night_lights`, couverture **complète** des 8 territoires, contrat inchangé |
| **B. Google Earth Engine** | Oui, + projet Google Cloud | Moyen | Même indicateur, agrégation zonale faite côté serveur |
| **C. OpenStreetMap via Geofabrik** | **Non** | Moyen | Change l'indicateur : densité de POI au lieu de radiance |

**Recommandation : l'option A.** Le compte EOG est gratuit et rapide, et c'est la seule
option qui laisse le contrat de données intact. VIIRS reste aussi le seul candidat qui
garantit une valeur pour **les 8 territoires sans exception**, ce qui en fait la seule
colonne complète du dataset — précieux quand les quatre autres ont des trous.

### 5.3 Si l'option C est choisie

```yaml
source_id:            OSM-GEOFABRIK-MAR
statut:               vérifiée (disponible, non retenue par défaut)
url:                  https://download.geofabrik.de/africa/morocco.html
date_verification:    2026-11-30   # HTTP 200
compte_requis:        non
```

> **Pourquoi Geofabrik et pas l'API Overpass.** L'API Overpass répond bien
> (`https://overpass-api.de/api/status`, HTTP 200 le 2026-11-30), **mais son
> `robots.txt` contient `Disallow: /api/` pour tous les agents.** La règle 4 impose de
> respecter `robots.txt` : interroger Overpass automatiquement serait contradictoire
> avec nos propres règles. Les extraits Geofabrik sont conçus pour le téléchargement en
> masse et ne posent pas ce problème. **Overpass est donc `écartée`.**

**Limite d'interprétation d'OSM (règle 8) :** OSM souffre d'un biais de complétude. Les
zones urbaines y sont bien mieux cartographiées que les zones rurales. Une densité de
POI plus faible à Ouezzane qu'à Tanger mesure autant l'activité des contributeurs OSM
que l'activité économique réelle. À présenter comme tel, sans ambiguïté.

### 5.4 Google Trends

Statut : `non testée`. Reste un repli de dernier recours. Deux limites connues qui la
rendent peu adaptée : la granularité géographique au Maroc est au mieux régionale, et
l'indice est **relatif** (0–100, normalisé par requête), donc **non comparable entre
territoires**. Utilisable comme série temporelle, jamais comme niveau.

---

## 6. Portail national open data

```yaml
source_id:            DATAGOV-MA
statut:               vérifiée, secondaire
url:                  https://data.gov.ma/fr
api:                  https://data.gov.ma/data/api/3/action/package_search   # CKAN, HTTP 200
date_verification:    2026-11-30
robots_txt:           ne restreint que les chemins techniques de Drupal
```

Le portail expose une **API CKAN fonctionnelle**. Une recherche sur « tourisme » renvoie
**17 jeux de données**. Mais les titres observés pointent vers des millésimes anciens
(« Indicateurs sectoriels - Tourisme 2010-2020 », « Indicateurs tourisme 2011 ») et un
niveau principalement national.

**Conclusion : pas retenu pour le MVP**, puisque le portail RGPH fournit mieux et plus
récent au niveau provincial. À reconsulter si un indicateur manque.

---

## 7. Déontologie d'accès (règles 3 et 4)

1. **Aucun contournement de protection.** Appliqué deux fois dans cette étape : refus de
   forcer `row_limit` par paramètre d'URL sur le portail RGPH, et refus de créer un
   compte EOG. Dans les deux cas la voie officielle est documentée à la place.
2. **Pas de scraping agressif.** Les vérifications de cette étape ont été espacées de
   2 à 3 secondes. Le pipeline devra conserver ce délai et un **cache local** dans
   `data_pipeline/.cache/`.
3. **`robots.txt` respecté**, y compris quand c'est gênant — cas d'Overpass, écartée
   pour cette seule raison.
4. **Conditions d'utilisation consignées**, y compris les contradictions constatées
   (licence VIIRS).

---

## 8. Journal des téléchargements

Une ligne par fichier réellement déposé dans `data/raw/`.

| Date | source_id | Fichier déposé | SHA-256 | Méthode | Opérateur |
|---|---|---|---|---|---|
| — | — | *aucun téléchargement à ce stade* | — | — | — |

---

## 9. Lacunes et risques, après vérification

| Indicateur | Lacune | Statut après étape 1 |
|---|---|---|
| `unemployment_rate` | Supposée indisponible par province | ✅ **Levée.** Le RGPH le fournit par commune. Mais ce n'est pas le chômage de l'EMO : à ne jamais mélanger. |
| `establishment_count` | Millésime supposé ancien | ✅ **Levée.** La CEE est de 2024. Reste à choisir le type d'établissement compté. |
| `population` | Aucune anticipée | ⚠️ **Nouvelle :** deux définitions officielles coexistent (municipale 36 490 591 / légale 36 828 330). À trancher. |
| `tourism_activity` | Couverture partielle | ⚠️ **Confirmée.** Maille « destination », PDF, EHTC seulement. Plusieurs provinces resteront vides. |
| `night_lights` | Aucune anticipée | ⛔ **Nouvelle et bloquante :** compte requis. Décision attendue (section 5.2). |
| `admin_code` | Code officiel introuvable | ⚠️ **Confirmée.** Le portail RGPH identifie les zones par un chemin textuel, pas par un code. Le champ reste `null`. |

---

## 10. Prochaine étape

Étape 2 — extraction. Elle ne peut pas commencer avant **trois décisions** :

1. Population **municipale** ou **légale** ?
2. `establishment_count` : quel type d'établissement ?
3. Source alternative : option A, B ou C de la section 5.2 ?

Une fois tranché, le pipeline télécharge les exports CSV du portail RGPH filtrés sur
TTA, les dépose dans `data/raw/` avec leur empreinte SHA-256, et renseigne la section 8.
