# Contrat de données — Territorial Pulse

**Statut :** v0.3.0 — en production, alimenté par des données réelles
**Responsable :** Personne 1 (Data Engineering)
**Dernière mise à jour :** 2026-11-30

Ce fichier est la **source de vérité** du format d'échange entre les trois périmètres.
Le backend (Personne 2) et l'analytics / frontend (Personne 3) peuvent coder contre ce
contrat **dès maintenant**, avant que les données réelles soient disponibles, en
utilisant `data/mock/`.

> **Règle de gouvernance :** tout changement de nom de champ, de type ou de structure
> est annoncé **avant** d'être appliqué, versionné ici (section *Journal des versions*),
> et accompagné d'une montée de version. Jamais de changement silencieux.

---

## 1. Périmètre MVP

| | |
|---|---|
| Région couverte | **Tanger-Tétouan-Al Hoceïma** (TTA) |
| Niveau géographique | Préfecture / Province |
| Granularité temporelle | Annuelle |
| Nombre de territoires | 8 |
| Nombre d'indicateurs | 5 (plafond fixé à 6) |

### 1.1 Table de référence des territoires

`territory_id` est **stable et immuable** : une fois publié, il ne change jamais, même si
le nom officiel du territoire évolue. Le frontend peut l'utiliser comme clé.

| territory_id | territory_name | Type | region |
|---|---|---|---|
| `TNG-01` | Tanger-Assilah | Préfecture | Tanger-Tétouan-Al Hoceïma |
| `TNG-02` | M'diq-Fnideq | Préfecture | Tanger-Tétouan-Al Hoceïma |
| `TNG-03` | Tétouan | Province | Tanger-Tétouan-Al Hoceïma |
| `TNG-04` | Fahs-Anjra | Province | Tanger-Tétouan-Al Hoceïma |
| `TNG-05` | Larache | Province | Tanger-Tétouan-Al Hoceïma |
| `TNG-06` | Ouezzane | Province | Tanger-Tétouan-Al Hoceïma |
| `TNG-07` | Chefchaouen | Province | Tanger-Tétouan-Al Hoceïma |
| `TNG-08` | Al Hoceïma | Province | Tanger-Tétouan-Al Hoceïma |

Les 8 territoires ont été **confirmés le 2026-11-30** dans l'arborescence géographique du
portail des résultats du RGPH 2024.

> ⚠️ **Le HCP n'écrit pas les noms comme nous.** Il écrit `Al Hoceima` (sans tréma) et
> `Tanger-Tétouan-Al Hoceima`. La colonne `territory_name` ci-dessus reste notre forme
> d'affichage, mais **le rapprochement avec les fichiers source doit se faire sur une clé
> normalisée** (minuscules, accents retirés, apostrophes et tirets uniformisés), jamais
> sur le nom affiché. Un rapprochement naïf perdrait des lignes en silence, ce que la
> règle 5 interdit.

Le champ `admin_code` reste **`null`** : le portail RGPH identifie les zones par un
chemin textuel hiérarchique (`Région -> Province -> Commune`) et non par un code
officiel. Vérifié le 2026-11-30. Il n'est **pas** inventé (règle 1).

---

## 2. Dictionnaire des indicateurs

| Clé | Libellé | Unité | Type | Domaine valide | Niveau géo. réellement disponible |
|---|---|---|---|---|---|
| `unemployment_rate` | Taux de chômage (recensement) | % | `float` | `0 – 100` | ✅ **Renseigné, 8/8** |
| `population` | **Population municipale** | habitants | `int` | `> 0` | ✅ **Renseigné, 8/8** |
| `establishment_count` | Établissements **à but lucratif** | unités | `int` | `>= 0` | ✅ **Renseigné, 8/8** |
| `tourism_activity` | Nuitées dans les hébergements classés | nuitées | `int` | `>= 0` | ⚠️ Destination, pas province |
| `night_lights` | Radiance nocturne moyenne (VIIRS) | nW·cm⁻²·sr⁻¹ | `float` | `>= 0` | ✅ **Renseigné, 8/8** — voir `data_sources.md` |

Niveaux vérifiés le 2026-11-30 source par source. Le détail est dans
[`data_sources.md`](data_sources.md).

### 2.1 Avertissements d'interprétation (règle 8)

- **`unemployment_rate`** — il s'agit du **taux de chômage du recensement RGPH 2024**,
  disponible jusqu'à la commune. Ce n'est **pas** le taux de chômage de l'Enquête sur la
  Main-d'œuvre (EMO), qui suit la définition du Bureau international du travail, est
  trimestriel et n'existe qu'aux niveaux national et régional. Les deux chiffres
  diffèrent par construction. L'interface doit nommer la mesure affichée et ne jamais
  juxtaposer les deux sans le dire. *(L'ENE citée dans la v0.1.0 a été remplacée par
  l'EMO ; l'identifiant `HCP-ENE-2024` est périmé.)*
- **`tourism_activity`** — ne couvre que les établissements **classés**. Exclut donc les
  locations entre particuliers, les maisons d'hôtes non classées et l'hébergement
  informel. Sous-estime structurellement les provinces rurales.
- **`night_lights`** — **signal indirect**, ce n'est pas une mesure économique. La
  radiance nocturne corrèle avec l'électrification, l'urbanisation et l'activité
  industrielle, mais elle est sensible à : l'éclairage public (décision politique, pas
  économique), les torchères et zones portuaires, la couverture nuageuse, la lumière
  lunaire, et les changements de technologie d'éclairage (passage au LED → baisse de
  radiance **sans** baisse d'activité). À lire comme une **tendance relative**, jamais
  comme un niveau absolu ni comme un substitut de PIB local.
- **Comparabilité inter-indicateurs** — les indicateurs ne proviennent pas tous de la
  même année (voir `indicator_years`). Ne jamais construire un indice composite sans
  afficher l'année de chaque composante.

---

## 3. Format JSON — `data/processed/territorial_data.json`

### 3.1 Structure

```json
{
  "metadata": {
    "dataset_version": "0.1.0",
    "contract_version": "0.3.0",
    "generated_at": "2026-11-30T00:00:00Z",
    "region_scope": ["Tanger-Tétouan-Al Hoceïma"],
    "reference_year": 2024,
    "territory_count": 8,
    "indicator_keys": [
      "unemployment_rate",
      "population",
      "establishment_count",
      "tourism_activity",
      "night_lights"
    ]
  },
  "territories": [
    {
      "territory_id": "TNG-01",
      "region": "Tanger-Tétouan-Al Hoceïma",
      "territory_name": "Tanger-Assilah",
      "admin_code": null,
      "year": 2024,
      "indicators": {
        "unemployment_rate": null,
        "population": null,
        "establishment_count": null,
        "tourism_activity": null,
        "night_lights": null
      },
      "sources": {
        "unemployment_rate": null,
        "population": null,
        "establishment_count": null,
        "tourism_activity": null,
        "night_lights": null
      },
      "indicator_years": {
        "unemployment_rate": null,
        "population": null,
        "establishment_count": null,
        "tourism_activity": null,
        "night_lights": null
      }
    }
  ]
}
```

### 3.2 Règles de sérialisation

1. **Clés d'indicateurs stables** — `indicators`, `sources` et `indicator_years`
   contiennent **exactement** les mêmes clés, dans le même ordre, pour **tous** les
   territoires. Une donnée absente est présente comme clé avec la valeur `null`. Le
   frontend n'a donc jamais à tester l'existence d'une clé.
2. **Jamais de valeur inventée** (règle 1) — absence = `null` en JSON, cellule vide en
   CSV (`NaN` à la lecture pandas). Jamais `0`, jamais `-1`, jamais `"N/A"`.
3. **`sources[k]`** est un **identifiant court** (`source_id`) qui renvoie au catalogue de
   provenance, pas une URL. Exemples : `"HCP-RGPH-2024-POP"`, `"HCP-CEE-2024"`. La
   traçabilité complète (URL, date de téléchargement, période, niveau géographique,
   fichier d'origine) vit dans `data/processed/sources_catalog.json` et
   `docs/data_sources.md` (règle 2).
4. Si `indicators[k]` est `null`, alors `sources[k]` et `indicator_years[k]` sont `null`.
5. Encodage **UTF-8** sans BOM, sauts de ligne `LF`. Les noms contiennent des accents et
   des apostrophes (`M'diq`, `Al Hoceïma`, `Tétouan`).

---

## 4. Format CSV — `data/processed/territorial_data.csv`

Le CSV est la **version strictement aplatie** du JSON : une ligne par couple
(territoire, année), aucune information supplémentaire, aucune information perdue sauf le
bloc `metadata`.

### 4.1 Colonnes, dans cet ordre

| # | Colonne | Type | Exemple |
|---|---|---|---|
| 1 | `territory_id` | texte | `TNG-01` |
| 2 | `region` | texte | `Tanger-Tétouan-Al Hoceïma` |
| 3 | `territory_name` | texte | `Tanger-Assilah` |
| 4 | `admin_code` | texte \| vide | |
| 5 | `year` | entier | `2024` |
| 6 | `unemployment_rate` | décimal \| vide | `11.4` |
| 7 | `population` | entier \| vide | `1275428` |
| 8 | `establishment_count` | entier \| vide | `41230` |
| 9 | `tourism_activity` | entier \| vide | `1842000` |
| 10 | `night_lights` | décimal \| vide | `18.73` |
| 11 | `src_unemployment_rate` | texte \| vide | `HCP-RGPH-2024-ACT` |
| 12 | `src_population` | texte \| vide | `HCP-RGPH-2024-POP` |
| 13 | `src_establishment_count` | texte \| vide | `HCP-CEE-2024` |
| 14 | `src_tourism_activity` | texte \| vide | `OBS-TOUR-TBN` |
| 15 | `src_night_lights` | texte \| vide | `VIIRS-GEE-V22` |
| 16 | `yr_unemployment_rate` | entier \| vide | `2024` |
| 17 | `yr_population` | entier \| vide | `2024` |
| 18 | `yr_establishment_count` | entier \| vide | `2024` |
| 19 | `yr_tourism_activity` | entier \| vide | `2024` |
| 20 | `yr_night_lights` | entier \| vide | `2023` |

### 4.2 Conventions CSV

- Séparateur **virgule** `,` — guillemets doubles `"` autour des champs contenant une
  virgule, encodage **UTF-8**, fin de ligne `LF`, séparateur décimal **point**.
- Pas de séparateur de milliers.
- Valeur manquante = **chaîne vide** (rien entre deux virgules).
- Ligne d'en-tête obligatoire, exactement les noms ci-dessus.
- Clé primaire : `(territory_id, year)` — unique, vérifiée par le contrôle qualité.
- Tri : `territory_id` croissant, puis `year` croissant.

### 4.3 Règle d'extension

Ajouter un indicateur `x` ajoute **trois** colonnes : `x`, `src_x`, `yr_x`, insérées dans
leurs blocs respectifs. Toute autre modification de colonne est un changement de contrat
et suit la règle de gouvernance.

---

## 5. Rapport qualité — `data/processed/data_quality_report.json`

Rien n'est supprimé en silence (règle 5) : doublons, manquants et valeurs aberrantes sont
**conservés dans les données** quand c'est possible et **signalés ici**.

```json
{
  "generated_at": "2026-11-30T00:00:00Z",
  "pipeline_version": "0.1.0",
  "dataset_version": "0.1.0",
  "coverage": {
    "territories_expected": 8,
    "territories_present": 0,
    "indicators_expected": 5,
    "cells_expected": 40,
    "cells_filled": 0,
    "completeness_rate": 0.0,
    "by_indicator": {}
  },
  "missing": [
    {
      "territory_id": "TNG-04",
      "indicator": "tourism_activity",
      "reason": "Non publié à ce niveau géographique",
      "sources_searched": ["OBS-TOUR-TBN"],
      "action": "laissé vide (NaN)"
    }
  ],
  "duplicates": [
    {
      "key": ["TNG-01", 2024],
      "occurrences": 2,
      "origin_files": [],
      "resolution": "conservé la ligne de la source de rang 1",
      "action": "signalé, non supprimé en silence"
    }
  ],
  "outliers": [
    {
      "territory_id": "TNG-08",
      "indicator": "night_lights",
      "value": 0.0,
      "method": "IQR x1.5",
      "bounds": [0.0, 0.0],
      "interpretation": "à vérifier manuellement",
      "action": "conservé et marqué"
    }
  ],
  "type_violations": [],
  "range_violations": [],
  "geo_level_mismatches": [
    {
      "indicator": "unemployment_rate",
      "requested_level": "province",
      "available_level": "region",
      "action": "valeur provinciale laissée vide"
    }
  ],
  "sources_used": [],
  "checks": [
    { "id": "C01", "description": "Clé (territory_id, year) unique", "status": "pending" },
    { "id": "C02", "description": "8 territoires TTA présents", "status": "pending" },
    { "id": "C03", "description": "Mêmes clés d'indicateurs partout", "status": "pending" },
    { "id": "C04", "description": "Types conformes au dictionnaire", "status": "pending" },
    { "id": "C05", "description": "Domaines de valeurs respectés", "status": "pending" },
    { "id": "C06", "description": "Toute valeur non nulle a une source", "status": "pending" },
    { "id": "C07", "description": "CSV et JSON strictement cohérents", "status": "pending" },
    { "id": "C08", "description": "Aucune donnée fictive hors data/mock/", "status": "pending" }
  ],
  "warnings": []
}
```

`status` ∈ `pass` | `fail` | `warn` | `pending` | `skipped`.

### 5.1 `display_guidance` — consignes d'affichage lisibles par le code

Le rapport qualité contient un bloc `display_guidance`, une entrée par indicateur.
Il existe pour que l'interface n'ait pas à relire cette documentation pour éviter un
contresens.

```json
"display_guidance": {
  "tourism_activity": {
    "coverage": "1/8",
    "years_present": [2019],
    "blank_means": "non mesuré — surtout pas zéro",
    "show_year_required": true,
    "partial_coverage": true,
    "notes": ["..."]
  }
}
```

| Champ | À quoi il sert |
|---|---|
| `coverage` | Combien de territoires sont renseignés. |
| `years_present` | Les millésimes réellement présents pour cet indicateur. |
| `blank_means` | Rappel : une case vide signifie « non mesuré », jamais « zéro ». |
| `show_year_required` | `true` quand le millésime diffère de l'année de référence : l'année **doit** alors être affichée à côté de la valeur. |
| `partial_coverage` | `true` quand certains territoires seulement sont renseignés : la carte doit distinguer visuellement « non mesuré » de « faible ». |
| `notes` | Précautions d'interprétation, y compris celles de la section 2.1. |

Ce bloc est **recalculé à chaque exécution**. Si la couverture s'améliore ou si les
millésimes s'alignent, les consignes se réduisent d'elles-mêmes : elles ne peuvent pas
devenir obsolètes.

---

## 6. Données fictives — `data/mock/`

Règle 7 : les données de test sont **séparées** et **clairement marquées**.

- Elles vivent uniquement dans `data/mock/`, jamais dans `data/processed/`.
- Leur `metadata` contient `"is_mock": true` et
  `"warning": "DONNÉES FICTIVES — NE PAS PUBLIER"`.
- Leurs `sources[k]` valent `"MOCK"`.
- Elles respectent le contrat à 100 %, ce qui permet au frontend de travailler dès
  maintenant et de basculer sur les données réelles en changeant **un seul chemin**.

---

## 7. Journal des versions du contrat

| Version | Date | Changement |
|---|---|---|
| 0.1.0 | 2026-11-30 | Création du contrat. 8 territoires TTA, 5 indicateurs. |
| 0.2.0 | 2026-11-30 | Sources vérifiées (étape 1). **Aucun nom de champ ni structure modifié.** Corrections factuelles : niveaux géographiques réels, identifiants de sources, millésimes, note sur l'orthographe HCP, justification de `admin_code`. |
| 0.3.0 | 2026-11-30 | Premières données réelles (étape 2). **Aucun nom de champ ni structure modifié.** Q1 tranchée : population **municipale**. Q2 tranchée : établissements **à but lucratif**. `population` et `establishment_count` renseignés pour les 8 territoires. |

### Décisions à valider par l'équipe

Trois points où le contrat initial était ambigu. Ils sont **proposés**, pas imposés.

1. **`indicator_years`** — bloc ajouté, parallèle à `indicators` et `sources`.
   *Pourquoi :* le contrat initial n'a qu'un `year` par territoire, mais les sources
   réelles ne sont pas forcément synchrones. L'étape 1 a amélioré la situation —
   population, chômage et établissements sont tous en 2024 — mais le tourisme et la
   source alternative gardent leurs propres millésimes. `year` devient l'**année de
   référence du millésime**, pas l'année de chaque valeur.
2. **`sources[k]` = identifiant court, pas URL.**
   *Pourquoi :* garder le CSV lisible et éviter de dupliquer la même URL 8 fois. La
   traçabilité complète exigée par la règle 2 est dans `sources_catalog.json`.
3. **`admin_code`** — champ présent, valeur `null` jusqu'à vérification.
   *Pourquoi :* mieux vaut réserver la colonne maintenant que casser le contrat plus tard.
   **Confirmé à l'étape 1 :** le portail RGPH n'expose aucun code officiel, seulement un
   chemin textuel. Le champ reste `null` pour le MVP.

---

## 8. Décisions tranchées et état réel du dataset

### 8.1 Décisions prises le 2026-11-30

| # | Question | Décision | Conséquence |
|---|---|---|---|
| Q1 | `population` : municipale ou légale ? | **Municipale** | Les 8 valeurs viennent du même tableau que les autres indicateurs, ce qui garantit leur cohérence. Le chiffre national correspondant est 36 490 591, pas 36 828 330. |
| Q2 | `establishment_count` : quel type ? | **À but lucratif seuls** | Mesure l'activité marchande. Exclut les 147 062 établissements de services publics, dont le nombre reflète l'implantation administrative. |
| Q3 | Source alternative | **VIIRS conservé**, compte EOG créé par la propriétaire du projet | Le contrat reste intact. L'intégration suit à l'étape 5. |
| Q4 | Garder `tourism_activity` malgré 1/8 et 2019 ? | **Gardé** | L'indicateur reste dans le contrat et dans les livrables. Les garde-fous d'affichage de la section 8.2 deviennent donc obligatoires, pas optionnels. |
| Q5 | Abandonner `night_lights` pour le MVP ? | **Abandonné** le 2026-12-03, puis **✅ levé le 2026-12-08** | L'enregistrement Earth Engine a été validé, l'export a tourné, et l'indicateur est renseigné pour les 8 territoires. |

#### Q5 en détail — le chemin parcouru, de l'abandon au déblocage

La décision Q5 est conservée telle qu'elle a été prise : un journal qu'on réécrit après
coup ne vaut rien. Le parcours est daté et vérifiable :

| Étape | Résultat |
|---|---|
| Téléchargement direct chez EOG | ⛔ Compte requis, non mentionné sur leur page produit |
| Création d'un compte EOG | ✅ Fait |
| Téléchargement avec ce compte | ⛔ Trois échecs. Leur page d'inscription annonce : *« Effective June 1 2026 EOG is limiting programmatic access via OpenID Client to paid subscribers »* |
| Test de connexion fourni par EOG | ⛔ Échoue aussi — l'accès gratuit est bien fermé |
| Bascule sur Google Earth Engine | ✅ Même produit, script autonome écrit et convertisseur testé |
| Compte et projet Cloud Earth Engine | ✅ Créés |
| Enregistrement non commercial du projet | ⛔ En attente de validation au 2026-12-03 — **motif de l'abandon** |
| Activation de l'API Earth Engine sur le projet | ✅ Le 2026-12-08 |
| Enregistrement du projet auprès d'Earth Engine | ✅ Le 2026-12-08 — l'étape distincte de l'activation de l'API |
| Exécution du script et export | ✅ **8 territoires sur 8**, millésime 2023 |

**Exigence satisfaite.** Le cahier des charges demandait « au moins une source
alternative réellement exploitée ». Elle l'est : la radiance nocturne VIIRS est
calculée sur les 8 territoires, depuis un satellite, par agrégation zonale sur leurs
limites administratives réelles.

**Le recours OpenStreetMap devient inutile.** Il reste documenté en section 5.3 du
registre des sources au cas où, mais il n'y a plus de raison d'y aller.

> **La leçon de Q5, qui vaut pour le rapport.** L'abandon était justifié au moment où
> il a été pris : l'accès était réellement bloqué. Ce qui a débloqué la situation n'est
> pas un contournement mais une distinction mal comprise au départ — **activer l'API
> Earth Engine sur un projet Cloud et enregistrer ce projet auprès d'Earth Engine sont
> deux démarches différentes**. Tant que la seconde manquait, le service refusait,
> API activée ou non.

**Pourquoi Q4 méritait d'être posée.** Un indicateur renseigné pour un seul territoire
sur huit, avec cinq ans de décalage, apporte peu au baromètre et peut induire en erreur
s'il est mal présenté. Il a été gardé en connaissance de cause : il documente une
réalité de la donnée territoriale marocaine, à condition d'être lu comme tel. Le
`data_quality_report.json` contient désormais un bloc `display_guidance` lisible par le
code, pour que l'interface n'ait pas à se fier à la bonne mémoire de qui la développe.

### 8.2 Taux de remplissage réel

Mesuré par `data_quality_report.json` le 2026-12-08 : **33 cellules sur 40, soit 82 %**.

| Indicateur | État | Couverture |
|---|---|---|
| `unemployment_rate` | ✅ réel | 8/8 — année 2024 |
| `population` | ✅ réel | 8/8 — année 2024 |
| `establishment_count` | ✅ réel | 8/8 — année 2024 |
| `night_lights` | ✅ réel | 8/8 — année 2023, voir avertissement ci-dessous |
| `tourism_activity` | ⚠️ partiel | **1/8 — année 2024**, voir avertissement ci-dessous |

> ⚠️ **`night_lights` est une DENSITÉ, pas une quantité.** C'est une radiance moyenne
> par unité de surface : un petit territoire très urbain sort haut, une province
> étendue dont la ville est noyée dans la campagne sort bas. M'diq-Fnideq (252 000
> habitants, 1 475 pixels) affiche 10,50 quand Tétouan (608 000 habitants, 11 310
> pixels) affiche 1,43.
>
> **Mesuré sur les 8 territoires :** la moyenne corrèle à **+0,45** avec la population,
> le total (moyenne × pixels) à **+0,88**. À présenter comme une *intensité
> d'urbanisation*, jamais comme un classement de poids économique. Le nombre de pixels
> est conservé dans la fiche de provenance, donc le total se recalcule sans refaire
> l'export.

> ⚠️ **`tourism_activity` demande une précaution d'affichage.** Une seule valeur existe,
> pour Tanger-Assilah, et elle date de **2019** alors que tout le reste est en 2024.
> Deux raisons : la source publie par « destination touristique » et non par province,
> et son dernier millésime, 2020, est l'année de la pandémie (−71 %), inutilisable.
> Le champ `yr_tourism_activity` porte `2019` : **l'interface doit afficher cette
> année**, sans quoi le lecteur croira comparer des chiffres contemporains. Une carte
> où sept territoires sur huit sont vides doit aussi le dire explicitement plutôt que
> de laisser croire à une activité nulle.

Les colonnes vides sont **présentes** dans le CSV et le JSON, avec la valeur `null` ou
une cellule vide. Le frontend peut donc coder les cinq indicateurs dès maintenant : le
schéma est complet même quand les données ne le sont pas encore.

### 8.2bis Jeu séparé — `exposure_data` (crash-test géopolitique)

> **Aucun champ de `territorial_data` n'est modifié.** Les expositions vivent dans
> **deux fichiers nouveaux et indépendants** : `data/processed/exposure_data.json` et
> `data/processed/exposure_data.csv`. Ce sont des **entrées de modèle de scénario**,
> pas des indicateurs du baromètre, et elles n'ont donc pas leur place dans le même
> fichier.

**Un canal sur six est calibrable avec des données réelles.** Les cinq autres sont
déclarés non couverts, chacun avec sa raison, dans le bloc `channels` du JSON.

| Canal | Couvert | Ce qui existe |
|---|---|---|
| Demande européenne | ✅ | `industrial_employment_share`, `large_establishment_employment_share` |
| Tourisme européen | ❌ | Nuitées par destination seulement, 1 territoire sur 8 |
| Transferts des MRE | ❌ | Aucun indicateur de migration dans les 29 jeux du portail |
| Économie frontalière | ❌ | Aucune statistique publique de l'emploi lié à Bab Sebta |
| Investissement public | ❌ | Budgets non ventilés par province |
| Crédit bancaire | ❌ | Régional au mieux — une valeur unique ne différencie aucune province |

#### Colonnes du CSV

| Colonne | Contenu |
|---|---|
| `territory_id`, `region`, `territory_name`, `year` | identité, comme dans le contrat principal |
| `industrial_employment_share` | part de l'emploi permanent dans l'industrie, 0–1 |
| `large_establishment_employment_share` | part de l'emploi permanent en établissements de 200 salariés et plus, 0–1 |
| `industrial_employment`, `large_establishment_employment`, `total_permanent_employment` | effectifs bruts, pour vérifier les parts |
| `src_*` | `source_id` de chaque part |

#### Trois précautions, à reprendre telles quelles dans le rapport

1. **Ce sont des proxies, pas des mesures d'exposition.** Le recensement économique ne
   dit pas si un établissement exporte. Une forte part d'emploi industriel rend une
   province *probablement* plus sensible à la demande européenne ; elle ne le démontre
   pas.
2. **Les valeurs ne sont pas normalisées.** Ce sont des parts, déjà entre 0 et 1 et
   comparables. Le min-max évoqué dans le cadrage du crash-test est un choix de modèle :
   il appartient à `analytics/`. Calculé ici, il changerait de résultat si un territoire
   était ajouté.
3. **`0.0` est une valeur mesurée, pas une absence.** Ouezzane, Chefchaouen et
   Al Hoceïma n'ont aucun emploi en établissement de 200 salariés et plus. Une cellule
   vide, elle, signifie toujours « non mesuré ».

#### Ce que les données disent de l'hypothèse du crash-test

Le cadrage pose que les moteurs de la région sont aussi les plus exposés. **Les données
le confirment**, et l'écart est net :

| Territoire | Part de l'emploi industriel | Part en établissements de 200+ |
|---|---|---|
| Fahs-Anjra | **85,1 %** | **80,3 %** |
| Tanger-Assilah | 54,2 % | 40,0 % |
| Larache | 31,6 % | 25,2 % |
| Tétouan | 27,0 % | 12,8 % |
| Ouezzane | 19,0 % | 0,0 % |
| Al Hoceïma | 13,2 % | 0,0 % |
| M'diq-Fnideq | 11,9 % | 4,6 % |
| Chefchaouen | 11,7 % | 0,0 % |

Contrôle de cohérence : la somme de l'emploi permanent des 8 provinces égale exactement
le total régional publié, 501 547.

### 8.3 Les contrôles qui valident l'extraction

Le rapport qualité confronte les valeurs provinciales au chiffre régional publié par la
même source. Deux formes de contrôle selon la nature de l'indicateur.

**Indicateurs additifs** — la somme des 8 provinces doit égaler le total régional :

| Indicateur | Somme des 8 provinces | Total régional publié | Écart |
|---|---|---|---|
| `population` | 4 008 655 | 4 008 655 | **0** |
| `establishment_count` | 124 653 | 124 653 | **0** |

**Indicateur non additif** — un taux ne se somme pas. On vérifie que la valeur régionale
est encadrée par les valeurs provinciales, propriété obligatoire d'une moyenne pondérée :

| Indicateur | Min provincial | Valeur régionale | Max provincial |
|---|---|---|---|
| `unemployment_rate` | 15,3 % (Tanger-Assilah) | **19,6 %** | 29,6 % (Ouezzane) |

C'est la meilleure preuve disponible que le rapprochement des noms et le filtrage par
niveau géographique sont corrects.

> ⚠️ **Rappel sur `unemployment_rate`.** 19,6 % au niveau régional peut surprendre face
> aux 10,5 % de chômage national que le HCP publie pour le T3/2026. Les deux chiffres
> sont corrects : le premier vient du **recensement**, le second de l'**Enquête sur la
> Main-d'œuvre**, avec une définition, une méthode et une période différentes.
> L'interface doit nommer la mesure affichée.
