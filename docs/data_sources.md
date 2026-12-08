# Registre des sources de données — Territorial Pulse

**Périmètre :** Personne 1 (Data Engineering)
**Statut :** étape 2 en cours — 2 indicateurs sur 5 intégrés avec des données réelles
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

| Indicateur | Source retenue | Statut | Couverture | Millésime |
|---|---|---|---|---|
| `unemployment_rate` | `HCP-RGPH-2024-ACT` | ✅ `intégrée` | **8/8 territoires** | 2024 |
| `population` | `HCP-RGPH-2024-POP` | ✅ `intégrée` | **8/8 territoires** | 2024 |
| `establishment_count` | `HCP-CEE-2024` | ✅ `intégrée` | **8/8 territoires** | 2024 |
| `tourism_activity` | `OBS-TOUR-MANUEL` | ⚠️ `intégrée, partielle` | **1/8** | **2024** |
| `night_lights` | `VIIRS-GEE-V22` | ✅ `intégrée` | **8/8 territoires** | 2023 |

**Taux de remplissage réel : 33 cellules sur 40, soit 82 %.**

Les trois indicateurs intégrés passent un contrôle de cohérence contre le chiffre
régional publié par la même source :

| Indicateur | Contrôle | Résultat |
|---|---|---|
| `population` | somme des 8 provinces = total régional | 4 008 655 = 4 008 655 ✅ |
| `establishment_count` | somme des 8 provinces = total régional | 124 653 = 124 653 ✅ |
| `unemployment_rate` | valeur régionale encadrée par les provinces | 15,3 % ≤ **19,6 %** ≤ 29,6 % ✅ |

Un taux ne se somme pas : pour `unemployment_rate`, le contrôle vérifie que la valeur
régionale tombe entre le minimum et le maximum provincial, propriété obligatoire d'une
moyenne pondérée.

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

### 3.1.1 La troncature à 10 000 lignes, et ce qu'on a pu en faire

C'est la principale difficulté technique du projet. Elle mérite un compte rendu complet,
y compris des tentatives écartées.

**Le constat.** Les tableaux du portail sont configurés avec `row_limit = 10000`. Un
export sans filtre renvoie donc exactement 10 000 lignes, très majoritairement
communales.

| Tableau | Lignes renvoyées | Provinces de TTA présentes |
|---|---|---|
| `676` établissements | 4 878 — **complet** | 8/8 ✅ |
| `807` population | 10 000 — tronqué | 8/8 ✅ (elles survivent à la troncature) |
| `666` activité / chômage | 10 000 — tronqué | **0/8** ❌ |

**Trois approches, deux écartées.**

1. **Relever `row_limit` par paramètre d'URL.** ⛔ Écartée. Dépasser une limite
   configurée par le site est une manipulation de paramètres (règle 3).
2. **Passer le filtre natif du tableau de bord dans `form_data` en GET.** ⛔ Tentée,
   sans effet. Les trois exports sont revenus **octet pour octet identiques** à la
   version non filtrée : l'endpoint d'export en GET ignore `extra_form_data`. Le
   pipeline détecte ce cas et affiche une alerte plutôt que d'exploiter un export
   silencieusement non filtré.
3. **POST `/api/v1/chart/data`.** ✅ **Retenue**, sur autorisation explicite de la
   propriétaire du projet. C'est l'endpoint que le tableau de bord public appelle
   lui-même, et le jeton CSRF s'obtient sans compte.

   Une première version de cette requête envoyait une **expression SQL** — le
   `COALESCE` qui fabrique la colonne `Zone`. Elle a été refusée, et à juste titre :
   envoyer du SQL dans le corps d'une requête a la forme d'une injection, même quand
   l'intention est légitime. La version retenue s'en passe entièrement : elle
   n'utilise que des **noms de colonnes** du jeu de données (`libelle_fr`,
   `libelle_prov`, `Milieu`, `Sexe`) et des **filtres d'égalité**.

**La requête demande volontairement moins que le tableau de bord lui-même :** une seule
région, aucune commune, un seul indicateur, et un `row_limit` de 2 000 — cinq fois en
dessous de la limite du site.

**Effet mesuré.** Le volume téléchargé passe de **2,3 Mo à 2,6 Ko**, soit environ mille
fois moins de charge sur le serveur du HCP, et chaque fichier brut fait désormais neuf
lignes — relisible d'un coup d'œil, ce qui rend l'extraction auditable à la main.

| Source | Avant (export non filtré) | Après (POST filtré) |
|---|---|---|
| `HCP-RGPH-2024-POP` | 864 869 o, 10 000 lignes | 837 o, 9 lignes |
| `HCP-RGPH-2024-ACT` | 978 442 o, 10 000 lignes, **0 province** | 791 o, 9 lignes, **8 provinces** |
| `HCP-CEE-2024` | 447 097 o, 4 878 lignes | 965 o, 9 lignes |

Les neuf lignes sont les 8 provinces plus une ligne régionale, cette dernière servant au
contrôle de cohérence et n'entrant pas dans le dataset.

### 3.1.2 Une subtilité sur les empreintes

Avant de passer au POST, un test de reproductibilité avait montré que les exports
tronqués renvoyaient **toujours les mêmes 10 000 lignes, mais dans un ordre différent**.

> ⚠️ **Conséquence : l'empreinte SHA-256 du fichier change à chaque téléchargement**
> alors que les données sont identiques. Le pipeline calcule donc aussi une
> **empreinte canonique**, sur les lignes triées, et c'est elle qui permet de vérifier
> qu'une source n'a pas bougé. Les deux figurent dans chaque fiche de provenance.

Ce garde-fou reste utile même avec le POST : il protège contre une fausse alerte de
« source modifiée » qui ne serait qu'un changement d'ordre.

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

### 4.1 Correction d'une erreur de l'étape 1

L'étape 1 concluait que les rapports PDF de l'Observatoire du Tourisme étaient
« publics et archivés ». **C'était faux**, et la vérification faite à l'étape 3 le
montre : chaque fiche de publication affiche

> *Prix de l'unité : GRATUITE — Veuillez Vous connecter gratuitement pour télécharger
> la publication*

Gratuit, mais **derrière un compte**. Vérifié sur « Tableau de Bord National décembre
2024 » et sur « Tourisme au Maroc en 2024 » : c'est systématique. L'erreur venait
d'avoir lu la liste des publications sans ouvrir une fiche.

Le pipeline ne crée pas de compte à la place de quelqu'un — même règle que pour VIIRS.

### 4.2 Source retenue à la place

```yaml
source_id:            DATAGOV-NUITEES-DEST
statut:               intégrée
organisme:            data.gov.ma (portail national open data)
produit:              Évolution des nuitées réalisées — EHTC par destination
date_verification:    2026-11-30
compte_requis:        non
format:               xlsx (9,7 ko)
licence:              Open Data Commons Open Database License (ODbL)
periode_fichier:      2012-2020
annee_retenue:        2019
destinations:         12 au total pour tout le Maroc
couverture_mvp:       1 territoire sur 8
```

**Ce qu'elle donne vraiment.** Le fichier ne contient que **12 destinations
touristiques** pour l'ensemble du Maroc. Pour notre région, **une seule** y figure :
Tanger-Assilah, avec 1 451 707 nuitées en 2019. Les sept autres territoires n'y sont
pas du tout — ce ne sont pas des destinations suivies.

| Territoire | Présent dans la source |
|---|---|
| TNG-01 Tanger-Assilah | ✅ |
| TNG-02 à TNG-08 | ❌ absents |

**Pourquoi 2019 et pas 2020.** Le fichier va jusqu'à 2020, mais c'est l'année de la
pandémie : les nuitées de Tanger-Assilah y tombent de 1 451 707 à 414 361, soit
**−71 %**. Publier ce chiffre comme « activité touristique » à côté d'indicateurs 2024
serait trompeur. 2019 est donc retenu, au prix d'un **décalage de cinq ans** avec le
reste du dataset. Ce décalage est visible dans `indicator_years` et dans la colonne
`yr_tourism_activity` du CSV, pas masqué. Changer `TOURISM_YEAR` dans
`data_pipeline/config.py` suffit à revenir sur ce choix.

**Périmètre couvert :** uniquement les établissements d'hébergement touristique
**classés** (EHTC). Exclut les locations entre particuliers, les maisons d'hôtes non
classées et l'hébergement informel. Sous-estime donc structurellement les zones
rurales — c'est-à-dire précisément les territoires déjà absents du fichier. Le biais
s'additionne au trou de couverture au lieu de le compenser.

### 4.3 Sources écartées pour le tourisme

| Source | Raison |
|---|---|
| Observatoire du Tourisme — rapports PDF | Compte requis (section 4.1) |
| Observatoire du Tourisme — tableau de bord interactif | « Débloquer un accès aux Statistiques Exclusives », compte requis |
| `https://www.tourisme.gov.ma/` | **HTTP 525**, échec de négociation TLS, le 2026-11-30 |
| `http://bds-tanger.hcp.ma/` — base statistique régionale du HCP | **Injoignable**, vérifié **deux fois** le 2026-11-30. Le DNS résout correctement (`194.204.215.32`), mais la connexion expire sur les ports 80 et 443 : le serveur est hors service ou filtré, ce n'est pas un problème de nom de domaine. C'était la piste la plus prometteuse, puisqu'elle aurait donné la maille provinciale. À retenter plus tard. |

---

## 5. Source alternative — la décision à prendre

L'exigence du projet est d'exploiter réellement **au moins une** source alternative.
La vérification a invalidé le premier choix.

### 5.0bis Décision Q5 — ✅ **levée le 2026-12-08**

> **La décision Q5 est caduque.** Elle est conservée ci-dessous telle qu'elle a été
> prise, parce qu'un journal de décisions qu'on réécrit après coup ne vaut rien.
>
> **Ce qui a changé :** l'enregistrement non commercial d'Earth Engine a été validé,
> le script a tourné, et l'export couvre les **8 territoires sur 8**. L'indicateur
> `night_lights` est intégré, en millésime 2023.
>
> **Conséquence :** l'exigence « au moins une source alternative réellement
> exploitée » est satisfaite, et le repli vers OpenStreetMap devient inutile.

---

#### Texte d'origine de la décision Q5, le 2026-12-03

> **Aucune source de radiance nocturne n'est accessible dans le temps du projet.**
> EOG a fermé l'accès gratuit, et l'enregistrement non commercial d'Earth Engine
> attend une validation d'éligibilité. La colonne reste dans le contrat, vide et
> documentée.
>
> **Le code écrit pour cet indicateur est conservé et reste testé** : le script Earth
> Engine, son convertisseur, l'agrégation zonale locale et les limites administratives
> des 8 provinces. Rien n'est à refaire si l'accès s'ouvre.
>
> **Conséquence assumée :** le cahier des charges demandait « au moins une source
> alternative réellement exploitée ». Aucune ne l'est. Le recours, si l'exigence doit
> être satisfaite, est OpenStreetMap via Geofabrik — sans compte ni API, mais avec un
> changement d'indicateur, donc de contrat.

### 5.0 `VIIRS-GEE-V22` — ✅ la source retenue, intégrée

```yaml
source_id:            VIIRS-GEE-V22
statut:               intégrée, 8/8 territoires
date_export:          2026-12-08
plateforme:           Google Earth Engine
jeu:                  NOAA/VIIRS/DNB/ANNUAL_V22
bande:                average_masked
annee:                2023
resolution:           463,83 m
compte_requis:        oui, gratuit pour la recherche et l'enseignement
date_verification:    2026-12-02
```

**Pourquoi cette voie.** L'accès direct chez EOG s'est fermé (section 5.1).
Earth Engine héberge **le même produit**, et surtout fait l'agrégation zonale
côté serveur : il n'y a plus de composite mondial de plusieurs centaines de
méga-octets à rapatrier, seulement un CSV de huit lignes.

**Le script est autonome.** `data_pipeline/earthengine/viirs_zonal.js` contient
**les 8 polygones du périmètre directement dans son code**, simplifiés à 0,001°
(environ 100 m), pour un écart de surface mesuré de **0,037 %** — négligeable
face à des pixels de 463 m. Trois conséquences :

- aucun téléversement d'asset à faire sur Earth Engine ;
- chaque polygone porte déjà son `territory_id`, donc **aucun rapprochement de
  noms** n'est nécessaire en sortie ;
- les limites utilisées sont exactement celles du reste du pipeline.

#### Les valeurs obtenues, et comment les lire

| Territoire | Radiance moyenne | Pixels | Total (moyenne × pixels) |
|---|---|---|---|
| Tanger-Assilah | 10,88 | 6 113 | 66 510 |
| M'diq-Fnideq | 10,50 | 1 475 | 15 483 |
| Fahs-Anjra | 4,72 | 4 248 | 20 052 |
| Tétouan | 1,43 | 11 310 | 16 160 |
| Al Hoceïma | 1,00 | 20 500 | 20 542 |
| Larache | 0,80 | 15 882 | 12 640 |
| Ouezzane | 0,44 | 12 473 | 5 464 |
| Chefchaouen | 0,35 | 22 603 | 8 006 |

> ⚠️ **La moyenne est une DENSITÉ, pas une quantité — et ça change le classement.**
>
> M'diq-Fnideq, petite préfecture côtière de 1 475 pixels, sort presque au niveau de
> Tanger-Assilah, qui en fait 6 113. À l'inverse Tétouan, dont la ville est noyée dans
> une province de 11 310 pixels, tombe à 1,43.
>
> **Mesuré sur les 8 territoires :** la moyenne corrèle à **+0,45** avec la population,
> le total à **+0,88**. Pour une lecture en « poids économique », c'est le total qu'il
> faudrait ; pour une lecture en « intensité d'urbanisation », la moyenne convient.
>
> Le contrat retient la **moyenne**, conformément au dictionnaire des indicateurs. Le
> nombre de pixels est conservé dans la fiche de provenance, donc le total se recalcule
> sans refaire l'export. **Ajouter le total comme second champ serait un changement de
> contrat, à annoncer avant d'être fait.**

**Le circuit :** coller le script dans `code.earthengine.google.com` → lancer la
tâche d'export → récupérer le CSV dans Google Drive → le déposer dans
`data/raw/` → `python -m data_pipeline.scripts.extract_viirs_gee`.

### 5.1 `VIIRS-EOG-V22` — ⛔ écartée, accès devenu payant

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

**Le constat, en deux temps.**

Le 2026-11-30 : la page de présentation est libre, mais **tout l'arbre de
téléchargement redirige vers un portail Keycloak** (`eogauth.mines.edu`). Trois URL
testées, toutes redirigées. Un compte est donc requis, alors que la page de
présentation ne le mentionne nulle part.

Le 2026-12-02 : **même avec un compte, le téléchargement échoue.** Trois tentatives sur
le fichier `VNL_npp_2023_global_vcmslcfg_v2_c202402081600.average_masked.dat.tif.gz`,
dont le nom est pourtant correct, et le fichier de test de connexion fourni par EOG
lui-même échoue aussi. L'explication figure sur leur page d'inscription :

> *Effective June 1 2026 EOG is limiting programmatic access via OpenID Client to paid
> subscribers.*

**L'accès gratuit est fermé.** La source est donc écartée et remplacée par
`VIIRS-GEE-V22` (section 5.0), qui donne le même produit.

> ⚠️ **Deux URL d'EOG m'ont induite en erreur, et méritent d'être notées.**
> `https://eogdata.mines.edu/register/` renvoie **404** alors que leur propre page
> produit y renvoie par un lien de navigation ; la vraie page est
> `https://eogdata.mines.edu/products/register/`. Et l'inscription elle-même n'a pas
> d'adresse fixe : elle passe par un lien « New user? Register » sur le formulaire de
> connexion, dont l'URL porte des jetons de session.

**Je n'ai pas créé de compte, et je ne le ferai pas.** Créer un compte au nom de
quelqu'un et saisir un mot de passe sort de ce que je dois faire à ta place. Si cette
source est retenue, **c'est toi qui crées le compte** (voir l'encadré ci-dessous),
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

### 5.2bis Limites administratives — `GEOBOUNDARIES-MAR-ADM2`

Nécessaires pour découper le raster VIIRS par territoire. Elles ne produisent aucun
indicateur par elles-mêmes.

```yaml
source_id:            GEOBOUNDARIES-MAR-ADM2
statut:               téléchargée
url_api:              https://www.geoboundaries.org/api/current/gbOpen/MAR/ADM2/
date_verification:    2026-11-30
compte_requis:        non
entites:              75 ADM2 au Maroc, dont les 8 du périmètre
licence:              Open Data Commons Open Database License 1.0 (ODbL)
source_amont:         OpenStreetMap / Wambacher
millesime:            2017
```

> ⚠️ **ODbL : licence à partage à l'identique.** Redistribuer une base dérivée de ces
> limites impose de la publier sous la même licence et d'attribuer OpenStreetMap. Ça ne
> gêne pas l'usage interne du projet, mais ça doit figurer dans les mentions si la carte
> est publiée.

> ⚠️ **Millésime 2017, contre 2024 côté HCP.** Ces polygones viennent d'OpenStreetMap et
> peuvent différer à la marge des limites officielles actuelles. Conséquence concrète :
> la radiance agrégée près d'une frontière provinciale est approximative. Acceptable
> pour un signal indirect, à ne pas présenter comme une mesure au mètre près.

**Piège de nommage rencontré.** geoBoundaries nomme les mêmes territoires de trois
façons : suffixe anglais (`Al Hoceima Province`), préfixe français
(`Province d'Ouezzane`), et parfois une traduction (`Tangier` au lieu de `Tanger`).
Le nom `"Prefecture de M'diq-Fnideq   "` cumulait même des espaces de fin et une
**troisième variante Unicode d'apostrophe**, différente de `'` et de `’`.

La fonction `normalize` du pipeline a donc été inversée : au lieu d'énumérer les
caractères à remplacer — bataille perdue d'avance — elle ne **garde** que les lettres et
les chiffres et remplace tout le reste par un tiret. Avec en plus le retrait des
mentions de statut administratif et une courte table d'alias, les 8 territoires
s'apparient sans exception.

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

## 6bis. Expositions aux chocs extérieurs — inventaire des six canaux

Le cadrage du crash-test géopolitique propose six canaux d'exposition et demande de
les calibrer avec des données réelles. Vérification faite le **2026-12-01**, jeu par
jeu, sur les **29 jeux de données** du portail RGPH 2024 : **un seul canal sur six est
calibrable au niveau provincial.**

| Canal | Statut | Constat |
|---|---|---|
| **Demande européenne** | ✅ `couvert` | Le jeu `cee_secteurs` publie l'**emploi permanent par secteur** et `cee_emploi` l'**emploi par taille d'établissement**, tous deux par province. Deux proxies solides de la dépendance à l'industrie exportatrice. |
| Tourisme européen | ❌ | Les nuitées ne sont publiées que par destination touristique, et une seule des huit entités y figure (§4.2). La ventilation par nationalité n'existe qu'au niveau national. |
| Transferts des MRE | ❌ | **Aucun indicateur de migration** dans les 29 jeux du portail. Le jeu démographie contient 11 indicateurs, tous de structure d'âge et de situation matrimoniale. L'Office des Changes publie au niveau national. |
| Économie frontalière | ❌ | Aucune statistique publique de l'emploi lié au passage de Bab Sebta. Les études citées sont ponctuelles, pas une série par province. |
| Investissement public | ❌ | Lois de finances et budgets régionaux ne sont pas ventilés par province sous une forme exploitable. |
| Crédit bancaire | ❌ | Bank Al-Maghrib publie au niveau régional au mieux. **Une valeur unique pour toute la région ne différencie aucune province**, donc n'apporte rien à un classement d'exposition. |

> **Pourquoi les cinq canaux non couverts restent vides.** Les remplir avec des valeurs
> plausibles leur donnerait l'apparence de mesures officielles. Le cadrage prévoit
> explicitement que les expositions sont « des hypothèses explicites et modifiables » :
> une hypothèse assumée par l'analyste est plus honnête qu'un chiffre d'allure
> statistique sans source. Ces canaux relèvent donc d'`analytics/`, pas de la couche
> données.

**Ce que la mesure dit de l'hypothèse du crash-test.** Le cadrage avance que les moteurs
de la région sont aussi les plus exposés, et demande de le confirmer. **C'est confirmé** :
Fahs-Anjra plafonne à 85,1 % d'emploi industriel et Tanger-Assilah à 54,2 %, contre
11,7 % à Chefchaouen. Détail complet en section 8.2bis du contrat de données.

Sortie : `data/processed/exposure_data.csv` et `.json`, **fichiers séparés** qui ne
modifient en rien `territorial_data`.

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

Une ligne par fichier réellement déposé dans `data/raw/`. L'empreinte donnée ici est
l'empreinte **canonique** (lignes triées), seule stable d'un téléchargement à l'autre.
La fiche complète de chaque fichier est dans `data/raw/<nom>.provenance.json`.

| Date | source_id | Fichier déposé | SHA-256 canonique | Taille |
|---|---|---|---|---|
| 2026-11-30 | `HCP-CEE-2024` | `HCP-CEE-2024__etablissements-economiques__2026-11-30.csv` | `e748732ffcc8f64f…` | 965 o |
| 2026-11-30 | `HCP-RGPH-2024-ACT` | `HCP-RGPH-2024-ACT__activite-economique__2026-11-30.csv` | `67c08a61ab95edfe…` | 791 o |
| 2026-11-30 | `HCP-RGPH-2024-POP` | `HCP-RGPH-2024-POP__population-municipale__2026-11-30.csv` | `5591526a9c9490d2…` | 837 o |

Méthode pour les trois : `POST /api/v1/chart/data` filtré, via `PoliteFetcher` (délai
minimum de 2 s entre requêtes, cache local dans `data_pipeline/.cache/`). Opérateur :
pipeline automatisé, étape `extract_rgph`.

Les fichiers bruts ne sont pas versionnés (règle 6), mais leurs **fiches de provenance
le sont** : `data/raw/<nom>.provenance.json` contient pour chacun l'URL, les colonnes et
filtres exacts de la requête, la date, la taille et les deux empreintes.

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

## 10. Prochaines étapes

Les trois décisions de l'étape 1 sont tranchées : population **municipale**,
établissements **à but lucratif**, et **VIIRS conservé** avec un compte EOG créé par la
propriétaire du projet.

### 10.1 `unemployment_rate` — réglé

Débloqué par le POST filtré décrit en 3.1.1. Les 8 provinces sont renseignées, de
15,3 % (Tanger-Assilah) à 29,6 % (Ouezzane), avec une valeur régionale de 19,6 %.

> ⚠️ **À redire chaque fois que ce chiffre est affiché.** Ces taux viennent du
> **recensement**, pas de l'Enquête sur la Main-d'œuvre. Le HCP publie 10,5 % de
> chômage national au T3/2026 selon l'EMO — un chiffre très inférieur, parce que la
> définition, la méthode et la période diffèrent. Juxtaposer les deux sans le dire
> serait trompeur.

### 10.2 `night_lights` — chaîne prête, export Earth Engine attendu

> **Mise à jour du 2026-12-02.** EOG ayant fermé l'accès gratuit, la voie retenue est
> Earth Engine (section 5.0). Le script `data_pipeline/earthengine/viirs_zonal.js` est
> prêt, autonome, et le convertisseur `extract_viirs_gee` est testé. Il ne manque que
> l'export lui-même.
>
> La chaîne décrite ci-dessous — lecture de GeoTIFF par fenêtre, agrégation zonale —
> reste dans le dépôt et reste testée : elle sert si le composite est obtenu par un
> autre moyen un jour.

### 10.2bis Chaîne locale, conservée

**Tout est écrit et testé sauf le téléchargement du raster.**

| Élément | État |
|---|---|
| Limites administratives des 8 provinces | ✅ en place (`GEOBOUNDARIES-MAR-ADM2`) |
| Lecture de GeoTIFF par fenêtre | ✅ écrite et testée |
| Agrégation zonale (moyenne par polygone) | ✅ écrite et testée |
| Branchement dans le contrat de données | ✅ fait |
| **Composite VIIRS lui-même** | ⛔ **manquant** |

Lancer `python -m data_pipeline.scripts.extract_viirs` affiche la marche à suivre
exacte : créer le compte, télécharger le fichier de la bande `average_masked` pour 2023,
le décompresser et le déposer dans `data/raw/` sous un nom conventionnel. Le pipeline
fait le reste sans modification de code.

> **Le pipeline ne demande jamais le mot de passe du compte EOG.** Deux voies sont
> prévues : le dépôt manuel du fichier, qui ne fait exister aucun secret, ou un jeton
> d'accès temporaire dans `.env`. Un mot de passe stocké dans un fichier finit par
> fuiter ; un jeton expire de lui-même.

> ⚠️ **L'inscription EOG n'a pas d'adresse fixe, et le lien évident est mort.**
> `https://eogdata.mines.edu/register/` renvoie **404**, alors que leur propre page
> produit y renvoie par un lien de navigation. Vérifié le 2026-12-02.
>
> Le vrai chemin : ouvrir n'importe quelle URL de téléchargement protégée, par
> exemple `https://eogdata.mines.edu/nighttime_light/annual/v22/2023/`. On est
> redirigé vers le portail Keycloak « Sign in to your account », et le lien
> **« New user? Register »** figure sous le formulaire. L'URL d'inscription porte
> des jetons de session (`tab_id`, `client_data`) : elle ne peut donc pas être
> notée une fois pour toutes.

**Deux obstacles techniques résolus en chemin**, documentés ici parce qu'ils se
reposeront sur une autre machine.

1. **`rasterio` est inutilisable sur la machine de développement.** Une stratégie de
   contrôle d'application Windows (WDAC / AppLocker) refuse de charger ses DLL. Ce
   n'est pas un défaut d'installation, et une protection système ne se désactive pas.
   Le pipeline lit donc le GeoTIFF avec `tifffile` (Python pur + `numpy` +
   `imagecodecs`) et construit les masques avec `shapely`, qui se chargent sans
   problème. Si `rasterio` fonctionne ailleurs, le code n'en dépend simplement pas.
2. **Le composite mondial pèse plusieurs gigaoctets** et ne tient pas en mémoire.
   `tifffile.imread(selection=...)` ne décode que les tuiles d'une fenêtre : on ne lit
   qu'environ 600 × 600 pixels autour du périmètre au lieu de 86 400 × 33 600.

**Quelle bande télécharger.** La bande voulue est la **moyenne avec fond masqué**, que
la page d'EOG définit comme « Average monthly radiance w/ background masked ». Il ne
faut **pas** prendre `average` tout court, qui conserve le fond et mélange bruit de
capteur et activité réelle.

> ⚠️ **La page d'EOG est incohérente avec elle-même sur l'orthographe.** Sa liste de
> bandes écrit `average-masked` avec un trait d'union, tandis que son unique lien de
> fichier réel utilise `lit_mask` avec un tiret bas. Aucun exemple de nom de fichier
> v2.2 ne figure sur la page : son gabarit de nommage ne correspond même pas à son
> propre lien. **Le pipeline ne devine donc aucun nom de fichier** : il accepte les deux
> orthographes et demande de repérer le fichier dans le listing.

**Taille.** EOG ne publie aucune taille. Par le calcul : 360° × 240 px/° = 86 400
colonnes, et 140° de latitude × 240 = 33 600 lignes, soit ~2,9 milliards de pixels. Le
GeoTIFF étant compressé en interne, le fichier réel est bien plus petit, mais il faut
prévoir plusieurs centaines de Mo et autant d'espace libre pour la décompression.

**Validation avant calcul.** `extract_viirs --verifier` contrôle le fichier déposé avant
tout calcul : lisibilité TIFF, présence des tags de géoréférencement, résolution de 15
secondes d'arc, couverture effective du périmètre, tuilage. Un fichier douteux arrête la
chaîne avec un message précis — une valeur fausse serait pire qu'une valeur absente
(règle 1). Les archives `.tif.gz` sont décompressées automatiquement, une seule fois.

**Tests.** Deux suites, toutes deux sur des rasters synthétiques dont chaque valeur est
connue par construction :

- `python -m data_pipeline.tests.test_geo` — lecture de fenêtre, moyenne sur raster
  constant, moyenne sur deux moitiés, exclusion des pixels `nodata`, chargement des 8
  limites réelles.
- `python -m data_pipeline.tests.test_viirs` — chaîne complète : décompression d'un
  `.tif.gz`, validation, découpage par polygone et écriture du CSV. Le raster de test
  porte un dégradé d'ouest en est, ce qui vérifie que les provinces obtiennent bien des
  valeurs *différentes* : un découpage défaillant donnerait partout la même moyenne.

Ces tests détournent `RAW_DIR` vers un dossier temporaire le temps de leur exécution.
Aucun fichier fabriqué ne peut atteindre `data/raw/` ni `data/processed/` (règles 1 et 7).
Ils ont d'ailleurs déjà servi : ils ont révélé deux bugs réels, un affichage de chemin
qui échouait hors du projet et une lecture de tags après fermeture du fichier.

### 10.3 Intégrer `tourism_activity`

Extraction de tableaux depuis les PDF mensuels de l'Observatoire. À faire en dernier :
c'est le travail le plus fragile, et il ne couvrira jamais les 8 territoires.
