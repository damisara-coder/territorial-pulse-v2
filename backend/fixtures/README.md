# ⚠️ backend/fixtures/ — DONNÉES FICTIVES DE DÉVELOPPEMENT (Personne 3)

**Tout ce qui se trouve dans ce dossier est inventé.** Les valeurs ont été saisies à la
main pour développer et tester l'API et le dashboard. Elles ne décrivent la réalité
d'aucun territoire marocain.

| Fichier | Imite | Ce que ce n'est PAS |
|---|---|---|
| `dev_territorial_data.json` | Le format des données de la Personne 1 (contrat A) | Des statistiques officielles ou alternatives |
| `dev_analytics_results.json` | Le format des résultats de la Personne 2 (contrat B) | Un calcul : aucune formule n'a été appliquée. Ces valeurs ne reproduisent pas le moteur Analytics et ne doivent pas servir à le valider. |

## Les trois origines de données, strictement séparées

| Origine | Emplacement | `meta.*.nature` renvoyé par l'API |
|---|---|---|
| Fixtures de développement (Personne 3) | `backend/fixtures/` | `dev_fixture` |
| Données fictives de l'équipe | `data/mock/` | `mock` |
| Données réelles (Personne 1) / résultats (Personne 2) | `data/processed/`, sortie Analytics | `real` (seulement si `is_mock: false`) |

La nature est lue dans le bloc `metadata` de chaque fichier, jamais supposée à partir de la
configuration. Un fichier sans `is_mock` est signalé comme `undeclared` et n'est jamais
présenté comme réel.

## Règles

1. Ces fichiers ne sont jamais copiés dans `data/processed/` ni dans `data/mock/`
   (ces dossiers appartiennent à la Personne 1).
2. Chaque entrée de `sources` vaut `"MOCK"`, ou `null` si la valeur est volontairement manquante.
3. Toute capture d'écran faite avec ces données montre le badge « Données fictives ».
4. Certaines valeurs sont `null` exprès, pour tester l'affichage des données manquantes
   (chômage indisponible au niveau provincial, tourisme non couvert, etc.).
5. Format, identifiants (`TNG-01` à `TNG-08`), noms et région suivent le contrat de données
   v0.3.0 de la Personne 1 (`docs/api_contract.md`, table §1.1). Seules les valeurs sont inventées.
6. Une valeur porte volontairement un millésime antérieur à l'année de référence
   (M'diq-Fnideq, nuitées 2024 = valeur de 2023), pour tester l'affichage des millésimes.

## Régénération

Ces fichiers sont versionnés tels quels. Pour changer une valeur, modifiez le JSON à la main
et relancez `pytest` dans `backend/` : les tests vérifient qu'ils respectent les schémas.
