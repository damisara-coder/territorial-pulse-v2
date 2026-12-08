# L'IA dans Territorial Pulse : laquelle, et pourquoi

Principe : **une IA qui prouve qu'elle décide mieux qu'une règle simple, et qui reste explicable.** Avec 8 provinces et environ 80 mois de données, une « IA » boîte noire sans validation serait un point faible devant un jury technique.

| Couche | Rôle | Ce qui est fait | Preuve donnée au jury |
|---|---|---|---|
| **Prédictive** | estimer le présent (nowcast) | compétition ridge / gradient boosting / forêt aléatoire / naïf sur le même test glissant (`models/nowcasting.py`, `CHALLENGERS`) | tableau des erreurs : on garde le meilleur, avec une justification chiffrée |
| **Non supervisée** | regrouper et détecter | typologie K-Means, alertes avec z robuste | rejeu de 2020 |
| **Prescriptive** | décider où investir | **optimiseur de budget** (`decision/budget_optimizer.py`) : allocation gloutonne marginale sous rendements décroissants, avec un réglage efficacité ↔ équité | bat le saupoudrage et le prorata de population ; frontière efficacité–équité |
| **Simulation** | tester des scénarios | simulateur, simulateur inverse, crash-test géopolitique | recalcul exact de l'indice |
| **Conversationnelle** (option) | interroger en langage naturel | à faire : assistant LLM qui **appelle les fonctions du moteur** (outils) au lieu d'inventer des chiffres | chaque réponse cite les chiffres du moteur |

## Phrases pour le jury
* « Nous avons mis trois modèles en compétition sur le même test, sans information future. Le modèle linéaire gagne sur nos données : la sobriété est un résultat, pas un manque. » (À vérifier sur les données réelles : si le gradient boosting gagne, on le dit et on l'adopte.)
* « Notre IA ne remplace pas le décideur. Elle lui montre le **prix de l'équité** : avec 500 MDH, favoriser les provinces en retard coûte X point de gain moyen et réduit l'écart de Y points. Le choix reste politique. »

## Optimiseur de budget, en bref
* 5 leviers : formation et insertion, entrepreneuriat, tourisme, zones d'activité et infrastructures, numérique. Chaque levier agit sur des indicateurs, avec des rendements décroissants selon le montant par habitant.
* Le levier tourisme est 3 fois moins efficace sans atout touristique identifié.
* L'algorithme affecte des tranches de 5 MDH là où le gain de TPI pondéré est le plus fort. C'est optimal pour des gains séparables et concaves.
* Objectif : Σ part de population × (1 + équité × besoin) × ΔTPI.
* **Limites** : les effets des leviers sont des hypothèses à calibrer (évaluations de programmes, littérature, ministères). Le résultat est un outil d'arbitrage, pas un budget à adopter tel quel.

## Option : assistant conversationnel (si l'équipe a le temps et une clé d'API)
* Un LLM reçoit la question du décideur, par exemple « Que se passe-t-il pour Al Hoceïma si les transferts des MRE baissent de 20 % ? ».
* Il appelle les fonctions du moteur comme outils : `what_if`, `stress_test`, `compare`, `optimise_budget`, `recommend`.
* Il répond en citant les résultats chiffrés.
* Garde-fous : aucune donnée personnelle, réponses limitées aux sorties du moteur, mention « données fictives » tant que c'est le cas.
