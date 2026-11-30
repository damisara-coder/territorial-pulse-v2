# Contrat de données — Territorial Pulse

**Statut :** v0.1.0 — gelé pour l'intégration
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

Le champ `admin_code` est prévu dans le schéma mais reste **`null`** jusqu'à ce que la
nomenclature officielle HCP soit vérifiée dans un document source. Il n'est **pas**
inventé (règle 1).

---

## 2. Dictionnaire des indicateurs

| Clé | Libellé | Unité | Type | Domaine valide | Niveau géo. réellement disponible |
|---|---|---|---|---|---|
| `unemployment_rate` | Taux de chômage | % | `float` | `0 – 100` | Régional (enquête par sondage) |
| `population` | Population légale | habitants | `int` | `> 0` | Provincial |
| `establishment_count` | Nombre d'établissements économiques | unités | `int` | `>= 0` | Provincial |
| `tourism_activity` | Nuitées dans les hébergements classés | nuitées | `int` | `>= 0` | Partiel (destinations suivies) |
| `night_lights` | Radiance nocturne moyenne (VIIRS) | nW·cm⁻²·sr⁻¹ | `float` | `>= 0` | Toute géométrie (calculé) |

### 2.1 Avertissements d'interprétation (règle 8)

- **`unemployment_rate`** — l'enquête nationale sur l'emploi du HCP est un sondage ; ses
  résultats ne sont publiés de façon robuste qu'au niveau **régional**. Si une valeur
  provinciale n'existe pas, le champ vaut `null` et la lacune est documentée. **Ne jamais
  répartir une valeur régionale sur les provinces** : ce serait une valeur inventée.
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
    "contract_version": "0.1.0",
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
   provenance, pas une URL. Exemples : `"HCP-RGPH-2024"`, `"VIIRS-VNL-V2-2023"`. La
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
| 11 | `src_unemployment_rate` | texte \| vide | `HCP-ENE-2024` |
| 12 | `src_population` | texte \| vide | `HCP-RGPH-2024` |
| 13 | `src_establishment_count` | texte \| vide | `HCP-REC-2019` |
| 14 | `src_tourism_activity` | texte \| vide | `OBS-TOUR-2024` |
| 15 | `src_night_lights` | texte \| vide | `VIIRS-VNL-V2-2023` |
| 16 | `yr_unemployment_rate` | entier \| vide | `2024` |
| 17 | `yr_population` | entier \| vide | `2024` |
| 18 | `yr_establishment_count` | entier \| vide | `2019` |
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
      "sources_searched": ["OBS-TOUR-2024"],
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

`status` ∈ `pass` | `fail` | `warn` | `pending`.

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

### Décisions à valider par l'équipe

Trois points où le contrat initial était ambigu. Ils sont **proposés**, pas imposés.

1. **`indicator_years`** — bloc ajouté, parallèle à `indicators` et `sources`.
   *Pourquoi :* le contrat initial n'a qu'un `year` par territoire, mais les sources
   réelles ne sont pas synchrones (RGPH 2024, VIIRS 2023, recensement économique 2019).
   Sans ce bloc, afficher les cinq indicateurs côte à côte serait trompeur. `year`
   devient l'**année de référence du millésime**, pas l'année de chaque valeur.
2. **`sources[k]` = identifiant court, pas URL.**
   *Pourquoi :* garder le CSV lisible et éviter de dupliquer la même URL 8 fois. La
   traçabilité complète exigée par la règle 2 est dans `sources_catalog.json`.
3. **`admin_code`** — champ présent, valeur `null` jusqu'à vérification.
   *Pourquoi :* mieux vaut réserver la colonne maintenant que casser le contrat plus tard.
