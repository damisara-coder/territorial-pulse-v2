# data/raw/ — fichiers sources bruts

**Le contenu de ce dossier n'est pas versionné** (voir `.gitignore`). Seuls ce manifeste
et le `.gitkeep` le sont. Les fichiers bruts sont souvent volumineux et parfois soumis à
des conditions de redistribution : on les garde en local et on versionne leur
**description**, pas leurs octets.

## Principe

Un fichier déposé ici est **immuable**. On ne le corrige jamais, on ne le renomme jamais,
on ne l'édite jamais dans Excel. Toute transformation se fait par code, en sortie, vers
`data/processed/`. C'est ce qui rend le pipeline reproductible : réexécuter le code sur
les mêmes fichiers bruts doit redonner exactement les mêmes livrables.

## Convention de nommage

```
<source_id>__<description-courte>__<AAAA-MM-JJ>.<ext>
```

`<AAAA-MM-JJ>` est la **date de téléchargement**, pas la période couverte par les données.

Exemples de forme :

```
HCP-RGPH-2024__population-provinces__2026-12-02.xlsx
VIIRS-VNL-V2-2023__composite-annuel__2026-12-05.tif
```

## Dépôt manuel (règle 3)

Si un site bloque le téléchargement automatique, le pipeline **s'arrête** et affiche une
consigne précise : quelle page ouvrir, quel fichier télécharger, sous quel nom le déposer
ici. Aucune protection n'est contournée.

Après chaque dépôt manuel, deux gestes obligatoires :

1. Renseigner la fiche de la source dans [`../../docs/data_sources.md`](../../docs/data_sources.md).
2. Enregistrer l'empreinte du fichier, qui sert de preuve d'intégrité :

```powershell
Get-FileHash -Algorithm SHA256 .\data\raw\<nom-du-fichier>
```

## Inventaire

| Fichier | source_id | Date de dépôt | Méthode |
|---|---|---|---|
| — | — | *vide à ce stade* | — |
