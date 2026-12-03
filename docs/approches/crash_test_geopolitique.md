# Crash-test géopolitique : l'angle qui nous distingue

## L'idée en une phrase
Les autres équipes mesurent la **santé** des territoires. Territorial Pulse mesure aussi leur **immunité** : que devient chaque province si l'Europe ralentit, si la frontière de Sebta ferme, si les transferts des MRE baissent, si le budget public ou le crédit se resserrent ?

> Phrase de pitch : « Un thermomètre dit si vous avez de la fièvre. Nous faisons aussi le crash-test : qui tient le choc quand l'Europe éternue ? »

C'est l'équivalent des *stress tests* que Bank Al-Maghrib et la BCE imposent aux banques, appliqué aux territoires. Le résultat contre-intuitif est le plus fort : **les moteurs de la région (Tanger, Fahs-Anjra) sont aussi les plus exposés**, parce qu'ils sont branchés sur l'Europe. Il faut le confirmer avec les données réelles.

## Pourquoi c'est pertinent pour la région Tanger-Tétouan-Al Hoceïma
La région est la plus ouverte du Maroc sur l'extérieur :
* **Europe** : Tanger Med, industrie automobile et zones franches exportatrices, agro-export de Larache vers l'UE ;
* **Diaspora** : forte émigration rifaine vers l'Espagne, les Pays-Bas et la Belgique. Les transferts et les retours estivaux (opération Marhaba) pèsent beaucoup à Al Hoceïma et Tétouan ;
* **Frontière** : l'économie de M'diq-Fnideq et de Tétouan a longtemps dépendu du passage de Bab Sebta ;
* **Budget et crédit** : programmes publics (Al Hoceïma Manarat Al Moutawassit, chantiers du Mondial 2030), coût du crédit fixé par Bank Al-Maghrib.

## Méthode (module `analytics/decision/crash_test.py`)
```
Δ indicateur(province) = Σ canaux  exposition[province][canal] × choc[canal] × élasticité[canal][indicateur]
```
Les variations d'indicateurs passent ensuite par le calcul exact du TPI (mêmes bornes, mêmes poids que le simulateur). Sorties :
* le TPI avant et après le choc, et le changement de rang, pour chaque scénario ;
* la **perte moyenne** sur les scénarios défavorables et l'indice de **résilience** (0–100) ;
* le profil **santé × immunité** : Fort et résilient / Fort mais exposé / Fragile mais abrité / Double vulnérabilité ;
* une règle de recommandation « Réduire la dépendance aux chocs extérieurs ».

Les expositions et élasticités sont **des hypothèses explicites et modifiables**, pas une boîte noire. C'est un outil de scénarios (« que se passerait-il si… »), pas une prévision.

## Calibrer les expositions avec des données réelles (avec P1)
Toutes les sources sont à vérifier avant utilisation (disponibilité, niveau provincial ou régional, licence).

| Canal | Indicateur d'exposition proposé | Source à vérifier |
|---|---|---|
| Demande européenne | part des emplois industriels exportateurs, trafic Tanger Med | Office des Changes (exportations par destination), rapports Tanger Med, RGPH 2024 (emploi par secteur) |
| Tourisme européen | part des nuitées de non-résidents européens | Observatoire du tourisme (arrivées par nationalité et par destination) |
| Transferts des MRE | part des ménages recevant des transferts, émigrés par province d'origine | Office des Changes (transferts mensuels, national), enquêtes HCP sur la migration |
| Économie frontalière | emplois liés au passage frontalier | études publiées sur le commerce frontalier de Bab Sebta |
| Investissement public | investissement public par habitant | lois de finances, budget de la Région, programmes territoriaux |
| Crédit bancaire | crédits par habitant ou par entreprise | Bank Al-Maghrib (statistiques de crédits et de dépôts par région) |

Méthode simple de calibration : pour chaque canal, prendre l'indicateur d'exposition par province et le ramener sur 0–1 (min-max), comme pour le TPI.

## Signaux extérieurs avancés : le « pouls externe »
Des séries mensuelles gratuites et récentes, à ajouter comme facteurs du nowcast et à tester avec l'analyse lead-lag (`analysis/comparison.py`, `lead_lag`) :
* production industrielle de la zone euro et de l'Espagne, chômage espagnol (Eurostat, INE) ;
* transferts des MRE et recettes de voyage (Office des Changes, mensuel) ;
* taux directeur de Bank Al-Maghrib, taux de change EUR/MAD ;
* prix du pétrole (Brent).

Question à tester : « La production industrielle européenne annonce-t-elle le TPI de Tanger avec X mois d'avance ? »

## Valider avec de vrais chocs (« expériences naturelles »)
La région a connu des chocs extérieurs datés. Ils permettent de vérifier que les signaux, la lumière nocturne en particulier, les ont bien captés, avec l'évaluateur de politique (`decision/policy_evaluation.py`) et le rejeu des alertes. **Dates à confirmer dans des sources officielles avant le rapport.**
* **Octobre 2019** : fin du commerce frontalier dit « atypique » à Bab Sebta, puis **fermeture de la frontière de mars 2020 à mai 2022**. Test : la luminosité et l'emploi de M'diq-Fnideq ont-ils décroché par rapport aux autres provinces ?
* **2020–2021** : opération Marhaba annulée puis perturbée, crise diplomatique avec l'Espagne en 2021, normalisation en 2022. Test : tourisme et transferts à Al Hoceïma et Tétouan.
* **2022–2023** : hausses du taux directeur de Bank Al-Maghrib. Test : créations d'entreprises.
* **2019** : montée en charge de Tanger Med 2. Test : Fahs-Anjra.

Si les satellites ont « vu » la fermeture de Bab Sebta dans les données réelles, c'est la meilleure slide du pitch : un choc géopolitique réel, détecté depuis l'espace.

## Ce qu'il ne faut pas dire
* Ne pas présenter les expositions de démonstration comme des mesures : ce sont des hypothèses à calibrer.
* Ne pas parler de causalité : le crash-test est une simulation conditionnelle.
* Rester factuel et neutre sur les sujets diplomatiques : on parle de chocs économiques, pas de positions politiques.
