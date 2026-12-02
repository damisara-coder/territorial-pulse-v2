# ⚠️ data/mock/ — DONNÉES FICTIVES

**Tout ce qui se trouve dans ce dossier est inventé.** Aucune valeur ici ne décrit la
réalité de la région Tanger-Tétouan-Al Hoceïma, ni d'aucun territoire marocain.

## À quoi ça sert

Permettre au backend et au frontend de développer contre le contrat de données **avant**
que les données réelles soient collectées. Les fichiers de ce dossier respectent
`docs/api_contract.md` à 100 %, structure et types identiques.

## Règles (règle 7)

1. Ces fichiers ne sortent **jamais** de `data/mock/`. Ils ne sont jamais copiés dans
   `data/processed/`.
2. Leur bloc `metadata` porte obligatoirement :
   ```json
   {
     "is_mock": true,
     "warning": "DONNÉES FICTIVES — NE PAS PUBLIER"
   }
   ```
3. Chaque entrée de `sources` vaut `"MOCK"`. Un `source_id` réel ici serait un mensonge
   de traçabilité.
4. Aucune capture d'écran, aucun chiffre de ce dossier ne figure dans le rapport, la
   soutenance ou une démonstration présentée comme un résultat. Si une démo utilise ces
   données, le mot « fictif » doit être visible à l'écran.

## Bascule vers les données réelles

Le passage se fait en changeant **un seul chemin** côté consommateur :

```
data/mock/territorial_data.json  →  data/processed/territorial_data.json
```

Rien d'autre ne change. C'est tout l'intérêt d'avoir figé le contrat d'abord.
