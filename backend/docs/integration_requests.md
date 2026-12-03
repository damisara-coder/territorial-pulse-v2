# Points à valider avec l'équipe — Personne 3

**Statut :** propositions en attente de validation collective. Rien ici n'est une convention
adoptée. Le backend et le frontend fonctionnent **sans** ces extensions : chacune est
optionnelle et rétrocompatible.

---

## 0. Pour toute l'équipe (bloquant)

| # | Constat | Question |
|---|---|---|
| E1 | **La répartition des rôles diffère entre le plan PDF et le README du dépôt.** Le PDF : P2 = Analytics, P3 = API + frontend. Le README : P2 = Backend/API (`backend/`), P3 = Frontend/Analytics (`frontend/`, `analytics/`). Le `.gitignore` attribue même le frontend à la Personne 2. | Qui est propriétaire de `backend/` et de `analytics/` ? Le travail en cours suit le PDF (P3 = `backend/` + `frontend/`, sans toucher à `analytics/`). |
| E2 | Le README annonce `docs/api_contract.md` comme « seule source de vérité », mais **le fichier n'existe sur aucune branche** (`main`, `dev`, `feature/data-pipeline`). | Quand sera-t-il publié ? Les schémas du backend sont alignés provisoirement sur la section 5 du PDF. |
| E3 | Le README ne liste pas de branche pour la Personne 3. | Utiliser `feature/frontend-api`, comme le prévoit le PDF ? |

## 1. À valider avec la Personne 1 (données)

| # | Proposition | Pourquoi | Impact si refusé |
|---|---|---|---|
| D1 | ✅ **Résolu (contrat v0.3.0)** : clé `territories`, appliquée par le backend. ~~Confirmer la structure de `territorial_data.json`.~~ | Le README parle d'une « version structurée, avec métadonnées » sans nommer la clé de la liste. | Une ligne à changer dans `data_service.py` (`items_key`). |
| D2 | ✅ **Résolu** : `is_mock: false` présent dans `data/processed/`. | Sans ce champ, le backend affiche « nature non déclarée » et ne présente jamais les données comme réelles. | Les vraies données resteraient marquées « non déclarées ». |
| D3 | ✅ **Résolu** : `metadata.generated_at` présent. | Afficher la date de mise à jour exigée par le PDF (MVP : « sources et dates visibles »). | La date de mise à jour ne pourra pas être affichée. |
| D4 | ✅ **Résolu** : table de référence §1.1 ; fixtures réalignées. | Les fixtures utilisent `TNG-01` à `TNG-08` provisoirement. | Aucun : les fixtures seront renommées. |
| D5 | ✅ **Résolu** : « Tanger-Tétouan-Al Hoceïma », avec accents. ~~Forme canonique de `region` ?~~ (« Tanger-Tetouan-Al Hoceima » dans le JSON du PDF, « Tanger-Tétouan-Al Hoceïma » dans le README). | Le filtre `?region=` compare des chaînes exactes. | Aucun si la valeur est stable. |
| D6 | `region_id` (optionnel). | Filtrer par identifiant plutôt que par nom. | Le nom continue de servir de clé. |
| D7 | Fichier GeoJSON des préfectures et provinces, avec une propriété contenant le `territory_id`. Source à choisir en équipe (GADM et OSM sont déjà en piste dans `docs/data_sources.md`), conforme au découpage administratif officiel. | Carte choroplèthe. Le frontend ne trace aucune frontière lui-même. | La carte reste remplacée par la grille classée. |
| D8 | ✅ **`indicator_years` résolu** (contrat §3) et intégré. `missing` vit dans `data_quality_report.json` : voir D10. | Afficher l'année réelle de chaque indicateur (ex. établissements plus anciens) et les lacunes. | Ces champs sont déjà transmis tels quels ; seul leur affichage dépend de leur forme. |
| D9 | Libellés, unités et limites d'interprétation de chaque indicateur (section 2.1 annoncée dans `api_contract.md`). | Le README demande de les reprendre « telles quelles dans l'interface ». | Le frontend utilisera des libellés provisoires, marqués comme tels. |
| D10 | ⏳ **Proposition en cours d'examen** : exposer `display_guidance`, `missing` et `sources_catalog.json`. Écart constaté : `DATAGOV-NUITEES-DEST` (nuitées) est utilisé dans `territorial_data.json` mais absent du catalogue. ~~Accès à `sources_catalog.json`.~~ | Afficher des sources cliquables et datées. | Seul le `source_id` sera affiché. |

## 2. À valider avec la Personne 2 (Analytics)

**État au 2026-12-03 :** la branche `features/analytics-engine` est intégrée. Le backend lit
`outputs/analytics.json` sans modifier le moteur. Résolus : A1 (fichier JSON), A2
(`is_synthetic`), A4 (`evidence`, sous forme d'objet), A5 (`meta.latest_period`), A6 et A7
(valeurs constatées), A8 (poids et couverture), A9 (composantes), A10 (rang fourni).

Points constatés lors de l'intégration, à transmettre à la Personne 2 :
- `analytics/tests/assistant/` importe `analytics.assistant`, absent de la branche : 2 fichiers
  de tests ne se chargent pas (les 54 autres tests passent).
- Avec une seule période, `trend.direction` vaut « stable » alors que `variation` est `null` :
  l'interface affiche « tendance non calculable ». Une valeur explicite (ex. `null`) serait plus sûre.
- La règle `high_dynamism` (« stable ou en hausse sur 12 mois ») se déclenche alors que
  `tpi_change_12m` vaut `null` : une évolution non calculée semble traitée comme satisfaite.
- A3 (`signal`) reste ouvert : `reason` est affiché à la place.


| # | Proposition | Pourquoi | Impact si refusé |
|---|---|---|---|
| A1 | Mode de livraison : fichier JSON `{"metadata": {...}, "results": [...]}`, fonctions Python, ou les deux. Nom et emplacement du fichier. | Le backend lit actuellement un fichier. Un second connecteur peut être ajouté sans toucher aux routes. | Aucun : l'adaptateur s'adapte. |
| A2 | `metadata.is_mock` dans le fichier de résultats. | Distinguer résultats fictifs et réels à l'écran. | Les résultats resteraient « non déclarés ». |
| A3 | Champ `signal` dans chaque recommandation (le signal économique détecté). | Exigé par le PDF (« type de signal détecté »). | Le frontend affiche `reason` à la place. |
| A4 | Champ `evidence` dans chaque recommandation : liste des clés d'indicateurs ou de scores qui la justifient. | Exigé par le PDF (« indicateurs qui la justifient »). Permet de surligner ces indicateurs. | Pas de lien visuel entre recommandation et indicateurs. |
| A5 | Champ `year` dans le résultat (ou dans `metadata`). | Savoir à quelle année se rapportent les scores. Sans lui, le backend suppose « dernière année disponible ». | Pas de courbe d'évolution du Pulse Score. |
| A6 | Valeurs possibles de `trend.direction` (proposition : `improving`, `stable`, `declining`) et unité de `trend.variation` (points de score ?). | Le PDF ne montre que `improving`. | Les valeurs inconnues seront affichées brutes. |
| A7 | Valeurs possibles de `priority` (proposition : `high`, `medium`, `low`) et leur définition. | Le PDF : « priorité, si définie et documentée ». | Les valeurs inconnues seront affichées brutes. |
| A8 | Pondérations utilisées (`weights`) et couverture du score (`coverage` : dimensions disponibles). | Le PDF demande d'afficher la couverture et de ne pas présenter les poids comme scientifiques. | Page Méthodologie sans les poids réels. |
| A9 | Libellés des clés de `scores` (`employment`, `business`, `tourism`, `night_lights`) et place de Google Trends (pondéré dans la formule, absent de `scores`). | Afficher la décomposition du score. | Libellés provisoires. |
| A10 | Classement : la Personne 2 fournit-elle un rang, ou le tri du `pulse_score` par l'API suffit-il ? | Éviter tout calcul en double. | L'API garde le tri simple, documenté comme tel. |

## 3. Ce que la Personne 3 s'engage à ne pas faire

- Écrire dans `data/`, `data_pipeline/`, `docs/` ou `analytics/`.
- Calculer ou corriger un score, une tendance ou une recommandation.
- Combler une valeur manquante ou reporter la valeur d'une autre année.
- Présenter comme réelle une donnée dont `is_mock` n'est pas explicitement `false`.
