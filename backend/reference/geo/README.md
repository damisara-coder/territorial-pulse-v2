# Limites de référence des 8 territoires

`tta_provinces.geojson` contient les limites réelles des 8 préfectures et provinces de
Tanger-Tétouan-Al Hoceïma, servies par `GET /api/geo/territories` pour la carte du frontend.

## Ordre d'utilisation par l'API

1. `BOUNDARIES_PATH`, s'il est défini ;
2. l'extraction geoBoundaries de la Personne 1
   (`python -m data_pipeline.scripts.extract_boundaries`, fichier
   `data/raw/GEOBOUNDARIES-MAR-ADM2__limites-provinces__*.geojson`, non versionné) ;
3. ce fichier, versionné, pour que la carte fonctionne sur toute machine sans téléchargement.

La réponse indique laquelle est utilisée (`origin` : `pipeline` ou `reference`) et le
frontend affiche la source et la licence sous la carte.

## Source

| | |
|---|---|
| Géométries | OpenStreetMap (limites administratives), mises en forme par le dépôt [morocco-map](https://github.com/yousfiSaad/morocco-map), fichier `data/provinces.json` (TopoJSON, 75 provinces) |
| Licence | ODbL 1.0 — mention obligatoire : « © contributeurs OpenStreetMap » |
| Commit source | voir `metadata.commit_source` et `metadata.sha256_source` dans le fichier |
| Rattachement | code ISO 3166-2 de chaque province (MA-TNG → TNG-01, MA-MDF → TNG-02, MA-TET → TNG-03, MA-FAH → TNG-04, MA-LAR → TNG-05, MA-OUZ → TNG-06, MA-CHE → TNG-07, MA-HOC → TNG-08), contrôlé par le nom |
| Précision | quantification TopoJSON de la source ≈ 0,0016° (≈ 150 m) ; frontières partagées entre provinces voisines, donc ni trou ni chevauchement |
| Contexte | les 5 provinces voisines hors région, sans données (repère visuel) |

Aucune géométrie n'est modifiée, hormis l'arrondi des coordonnées à 1e-5° et l'orientation
des anneaux selon la RFC 7946.

## Contrôles enregistrés dans `metadata`

- `controle_villes` : 12 villes de référence (chefs-lieux et grandes villes) tombent
  chacune dans le bon territoire, et dans aucun autre ; Ceuta, ville espagnole enclavée
  contre M'diq-Fnideq, n'est dans aucun territoire (test backend).
- `controle_hcp` : comparaison avec les communes officielles du RGPH (HCP, « Maroc en
  carte », extraites par le dépôt geomaroc-Raw-data). Ces extractions présentent un
  décalage constant d'environ 0,18° en latitude (Asilah y tombe dans Larache, Ksar El Kébir
  hors région) ; une fois ce décalage retiré, les deux sources attribuent le même territoire
  à 95,7 % des points d'une grille de 0,01°, avec des surfaces à moins de 1 % près, sauf pour
  M'diq-Fnideq (232 km² contre 265 km²). Les géométries du HCP ne sont pas recopiées.

## Reconstruire

```bash
git clone --depth 1 https://github.com/yousfiSaad/morocco-map /tmp/morocco-map
git clone --depth 1 https://github.com/AmineAndam04/geomaroc-Raw-data /tmp/geomaroc   # facultatif
cd backend
python -m scripts.build_reference_boundaries /tmp/morocco-map/data/provinces.json \
  --commit "$(git -C /tmp/morocco-map rev-parse HEAD)" \
  --hcp /tmp/geomaroc/raw_data/Tanger-Tetouan-Al-Hoceima
```

Le script s'arrête en erreur si un code ISO manque, si un nom ne correspond pas, ou si une
ville de contrôle tombe dans le mauvais territoire.

## Pourquoi pas directement geoBoundaries ?

C'est la source retenue par la Personne 1 et l'API la préfère dès que son extraction est
présente. Le fichier geoBoundaries n'est simplement pas versionné (`data/raw/` est ignoré) :
sans ce fichier de référence, la carte n'apparaîtrait qu'après avoir lancé l'extraction.
