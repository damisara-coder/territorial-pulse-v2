# Données réelles de P1 (Data Engineering)

Copie **non modifiée** des livrables de P1, prise sur la branche `data-engineering`
du dépôt d'équipe `damisara-coder/territorial-pulse-v2` (commit `670eb76`, 2026-12-02).

| Fichier | Contenu |
|---|---|
| `territorial_data.csv` / `.json` | 8 provinces, année de référence 2024 : chômage (recensement), population municipale, établissements à but lucratif, nuitées (1/8, millésime 2019), luminosité (0/8) |
| `exposure_data.csv` / `.json` | part de l'emploi industriel et de l'emploi en établissements de 200+ salariés (HCP-CEE-2024) : sert à calibrer le canal « demande européenne » du crash-test |
| `data_quality_report.json` | couverture, valeurs manquantes et leur raison, contrôles, consignes d'affichage |
| `sources_catalog.json` | traçabilité de chaque source (URL, date, empreinte) |

Ne pas éditer ces fichiers à la main : en cas de nouvelle livraison de P1, les recopier depuis le dépôt d'équipe.
