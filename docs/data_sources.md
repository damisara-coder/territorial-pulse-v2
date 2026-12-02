# Registre des sources de données — Territorial Pulse

**Périmètre :** Personne 1 (Data Engineering)
**Statut :** étape 0bis — aucune source encore vérifiée ni téléchargée
**Dernière mise à jour :** 2026-11-30

Ce fichier applique la **règle 2** : chaque valeur publiée dans
`data/processed/territorial_data.csv` doit être traçable jusqu'à une ligne de ce
registre. Une valeur sans ligne ici est un bug, pas une donnée.

> **Avertissement important sur l'état de ce document.**
> À l'étape 0bis, **aucune URL ci-dessous n'a été ouverte, vérifiée ou téléchargée**.
> La section 3 est une liste de **pistes à explorer**, pas un inventaire de sources
> confirmées. Chaque entrée porte un statut explicite. Rien ne passe au statut
> `vérifiée` sans que la page ait été consultée et le fichier déposé dans `data/raw/`.

---

## 1. Comment lire ce registre

Chaque source confirmée reçoit un `source_id` court et stable, utilisé dans le champ
`sources` du contrat de données. Format : `ORGANISME-PRODUIT-ANNÉE`.

Exemples de forme : `HCP-RGPH-2024`, `VIIRS-VNL-V2-2023`, `OBS-TOUR-2024`.

### Statuts possibles

| Statut | Signification |
|---|---|
| `piste` | Source citée dans le plan, pas encore ouverte. |
| `vérifiée` | Page consultée, données confirmées existantes au bon niveau géographique. |
| `téléchargée` | Fichier déposé dans `data/raw/`, empreinte SHA-256 enregistrée. |
| `intégrée` | Données extraites et présentes dans `data/processed/`. |
| `écartée` | Source inutilisable — la raison est obligatoire. |
| `manuelle` | Téléchargement automatique bloqué (règle 3) — dépôt à la main requis. |

---

## 2. Fiche de traçabilité (modèle obligatoire)

Toute source passée au statut `téléchargée` reçoit une fiche complète. Les neuf champs
sont obligatoires ; `inconnu` est une réponse acceptable, une invention ne l'est pas.

```yaml
source_id:            HCP-RGPH-2024
statut:               téléchargée
organisme:            Haut-Commissariat au Plan (HCP)
indicateurs_fournis:  [population]
url_page:             ""        # page de consultation
url_fichier:          ""        # lien direct du fichier téléchargé
date_telechargement:  ""        # AAAA-MM-JJ
periode_couverte:     ""        # ex. 2024
niveau_geographique:  ""        # national | régional | provincial | communal
fichier_origine:      ""        # data/raw/<...>
format:               ""        # xlsx | csv | pdf | api | geotiff
sha256:               ""
licence:              ""        # conditions d'utilisation constatées
methode_acces:        ""        # téléchargement manuel | requête HTTP + cache
notes:                ""        # ruptures de série, redéfinitions, limites
```

---

## 3. Sources candidates (toutes au statut `piste`)

### 3.1 Indicateurs officiels

| source_id provisoire | Organisme | Indicateur visé | Niveau géo. espéré | Statut | Risque identifié |
|---|---|---|---|---|---|
| `HCP-RGPH-2024` | Haut-Commissariat au Plan | `population` | Provincial | `piste` | Faible — recensement publié par province. |
| `HCP-ENE-2024` | HCP, enquête nationale sur l'emploi | `unemployment_rate` | Régional seulement | `piste` | **Élevé** — probablement indisponible par province. Laisser `null` le cas échéant. |
| `HCP-REC-ECO` | HCP, recensement économique | `establishment_count` | Provincial | `piste` | Moyen — millésime possiblement ancien, décalage avec les autres indicateurs. |
| `OMPIC-CREA` | OMPIC | `establishment_count` (créations) | Régional ou provincial | `piste` | Moyen — mesure des *créations*, pas du *stock*. Les deux ne sont pas interchangeables. |
| `OBS-TOUR` | Observatoire du Tourisme / Ministère du Tourisme | `tourism_activity` | Destinations suivies | `piste` | **Élevé** — couverture partielle, provinces rurales probablement absentes. |
| `DATAGOV-MA` | data.gov.ma (portail open data) | plusieurs | variable | `piste` | Moyen — fraîcheur et granularité à vérifier jeu par jeu. |

### 3.2 Source alternative (au moins une réellement exploitée)

| source_id provisoire | Produit | Indicateur | Statut | Pourquoi ce choix |
|---|---|---|---|---|
| `VIIRS-VNL-V2` | VIIRS Nighttime Lights, composites annuels | `night_lights` | `piste` | **Candidat retenu en priorité.** Couverture mondiale homogène, donc calculable pour les 8 territoires sans trou, ce qui en fait le seul indicateur à couverture complète garantie. Nécessite les limites administratives (GADM ou OSM) pour l'agrégation zonale. |
| `GTRENDS` | Google Trends | signal d'intérêt | `piste` | Repli. Granularité géographique au mieux régionale au Maroc, et l'indice est **relatif** (0–100), donc non comparable entre territoires. À n'utiliser que comme série temporelle, jamais comme niveau. |
| `OSM-POI` | OpenStreetMap (Overpass) | densité de POI | `piste` | Repli. Biais de complétude majeur : OSM est mieux cartographié en zone urbaine, ce qui crée un faux gradient ville / campagne. |

### 3.3 Géométries administratives (nécessaires pour VIIRS)

| source_id provisoire | Produit | Usage | Statut |
|---|---|---|---|
| `GADM-MAR-2` | GADM niveau 2 | Polygones provinciaux pour l'agrégation zonale VIIRS | `piste` |
| `OSM-ADMIN` | OSM `admin_level` | Alternative aux polygones GADM | `piste` |

---

## 4. Déontologie d'accès (règles 3 et 4)

1. **Aucun contournement de protection.** Si un site bloque le téléchargement
   automatique (captcha, détection de robot, session obligatoire), le pipeline
   s'arrête et consigne la source au statut `manuelle`, avec une consigne précise :
   quel fichier télécharger, depuis quelle page, et sous quel nom le déposer dans
   `data/raw/`.
2. **Pas de scraping agressif.** Toute requête HTTP respecte : un délai minimum entre
   deux appels, un `User-Agent` générique identifiant un client automatisé, le respect
   de `robots.txt`, et un **cache local** dans `data_pipeline/.cache/` pour qu'une
   relance du pipeline ne retélécharge rien.
3. **Conditions d'utilisation.** La licence ou les conditions constatées sont notées
   dans la fiche de chaque source. Une source sans conditions claires est signalée
   avant intégration, pas intégrée en silence.
4. **Préférence au téléchargement manuel.** Quand une source publie un fichier à
   télécharger, on le télécharge une fois à la main et on le versionne par son
   empreinte SHA-256, plutôt que de taper sur le serveur à chaque exécution.

---

## 5. Journal des téléchargements

Une ligne par fichier réellement déposé dans `data/raw/`. Tenu à jour à chaque
exécution du pipeline.

| Date | source_id | Fichier déposé | SHA-256 | Méthode | Opérateur |
|---|---|---|---|---|---|
| — | — | *aucun téléchargement à ce stade* | — | — | — |

---

## 6. Lacunes connues

Les lacunes sont documentées **dès qu'elles sont anticipées**, pas seulement
constatées (règle 1).

| Indicateur | Territoires concernés | Lacune anticipée | Traitement prévu |
|---|---|---|---|
| `unemployment_rate` | Les 8 provinces | Donnée probablement publiée au niveau régional uniquement | Valeur provinciale laissée vide. Aucune répartition, aucune estimation. |
| `tourism_activity` | Fahs-Anjra, Ouezzane, probablement d'autres | Hors périmètre des destinations suivies | Valeur laissée vide, consignée dans `missing`. |
| `establishment_count` | Les 8 provinces | Millésime possiblement antérieur aux autres indicateurs | Année réelle publiée dans `indicator_years`, jamais alignée de force sur `year`. |

---

## 7. Prochaine étape

Étape 1 — exploration des sources : ouvrir chaque piste de la section 3, confirmer
l'existence des données au niveau provincial, et faire passer chaque ligne de `piste` à
`vérifiée` ou `écartée` avec une raison. Aucun code d'extraction n'est écrit avant que
cette section soit tranchée.
