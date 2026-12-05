"""Construit le fichier de limites de référence des 8 territoires (carte du frontend).

Usage (depuis backend/) :
    python -m scripts.build_reference_boundaries <morocco-map>/data/provinces.json \
        --commit <hash du dépôt source> [--hcp <geomaroc-Raw-data>/raw_data/Tanger-Tetouan-Al-Hoceima]

Source : dépôt « morocco-map » (github.com/yousfiSaad/morocco-map), TopoJSON des 75
provinces et préfectures, identifiants ISO 3166-2, licence ODbL 1.0 (géométries issues
d'OpenStreetMap). Ce fichier ne remplace pas l'extraction geoBoundaries de la Personne 1
(`python -m data_pipeline.scripts.extract_boundaries`) : l'API la préfère quand elle existe.

Le rattachement aux territoires se fait par code ISO 3166-2, puis est contrôlé par le nom.
Les provinces voisines hors région sont ajoutées comme contexte (non colorées, non
cliquables). Aucune géométrie n'est modifiée, hormis l'arrondi à 1e-5 degré (≈ 1 m, sous
la précision de quantification de la source, ≈ 150 m).

Option --hcp : contrôle croisé avec les communes officielles du HCP (« Maroc en carte »,
RGPH, géoserveur rgphencartes.hcp.ma, extraites par le dépôt geomaroc-Raw-data). Le
script compare, sur une grille de points, la province attribuée par chaque source et
écrit les résultats dans le fichier produit. Les géométries HCP ne sont pas recopiées.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "reference" / "geo" / "tta_provinces.geojson"

# Code ISO 3166-2 → identifiant stable et nom attendus (data_pipeline/config.py, TERRITORIES).
ISO_TO_TERRITORY: dict[str, tuple[str, str]] = {
    "MA-TNG": ("TNG-01", "Tanger-Assilah"),
    "MA-MDF": ("TNG-02", "M'diq-Fnideq"),
    "MA-TET": ("TNG-03", "Tétouan"),
    "MA-FAH": ("TNG-04", "Fahs-Anjra"),
    "MA-LAR": ("TNG-05", "Larache"),
    "MA-OUZ": ("TNG-06", "Ouezzane"),
    "MA-CHE": ("TNG-07", "Chefchaouen"),
    "MA-HOC": ("TNG-08", "Al Hoceïma"),
}
# Fichiers communaux HCP du dépôt geomaroc-Raw-data → identifiant.
HCP_FILES = {
    "Tanger-Assilah.xml": "TNG-01", "Mdiq-Fnidq.xml": "TNG-02", "Tetouan.xml": "TNG-03",
    "Fahs-Anjra.xml": "TNG-04", "Larache.xml": "TNG-05", "Ouezzane.xml": "TNG-06",
    "Chefchaouen.xml": "TNG-07", "Al-Hoceima.xml": "TNG-08",
}

Ring = list[list[float]]


def normalize(text: str) -> str:
    """Minuscules, sans accents ni ponctuation (Tétouan → tetouan, M'diq → mdiq)."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", text.lower())


# --- TopoJSON -------------------------------------------------------------------------

def decode_arcs(topology: dict) -> list[list[tuple[float, float]]]:
    scale = topology["transform"]["scale"]
    translate = topology["transform"]["translate"]
    arcs = []
    for arc in topology["arcs"]:
        x = y = 0
        points = []
        for dx, dy in arc:
            x += dx
            y += dy
            points.append((x * scale[0] + translate[0], y * scale[1] + translate[1]))
        arcs.append(points)
    return arcs


def ring_from_arcs(indexes: list[int], arcs: list[list[tuple[float, float]]]) -> Ring:
    ring: list[tuple[float, float]] = []
    for index in indexes:
        points = arcs[index] if index >= 0 else list(reversed(arcs[~index]))
        ring.extend(points if not ring else points[1:])
    return [[round(x, 5), round(y, 5)] for x, y in ring]


def arc_ids(geometry: dict) -> set[int]:
    polygons = geometry["arcs"] if geometry["type"] == "MultiPolygon" else [geometry["arcs"]]
    return {i if i >= 0 else ~i for polygon in polygons for ring in polygon for i in ring}


def to_geojson_geometry(geometry: dict, arcs: list) -> dict:
    polygons = geometry["arcs"] if geometry["type"] == "MultiPolygon" else [geometry["arcs"]]
    coords = [[orient(ring_from_arcs(ring, arcs), exterior=k == 0) for k, ring in enumerate(polygon)]
              for polygon in polygons]
    if len(coords) == 1:
        return {"type": "Polygon", "coordinates": coords[0]}
    return {"type": "MultiPolygon", "coordinates": coords}


# --- Géométrie plane (lon/lat, correction cos(lat) pour les surfaces) -----------------

def signed_area(ring: Ring) -> float:
    return sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1)) / 2


def orient(ring: Ring, exterior: bool) -> Ring:
    """RFC 7946 : extérieur anti-horaire, trous horaires."""
    ccw = signed_area(ring) > 0
    return ring if ccw == exterior else list(reversed(ring))


def polygons_of(geometry: dict) -> list[list[Ring]]:
    return [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]


def area_km2(geometry: dict) -> float:
    total = 0.0
    for polygon in polygons_of(geometry):
        for k, ring in enumerate(polygon):
            lat = sum(p[1] for p in ring) / len(ring)
            kx, ky = 111.32 * math.cos(math.radians(lat)), 110.57
            a = abs(signed_area([[p[0] * kx, p[1] * ky] for p in ring]))
            total += a if k == 0 else -a
    return total


def inside(point: tuple[float, float], polygons: list[list[Ring]]) -> bool:
    x, y = point
    hit = False
    for polygon in polygons:
        for ring in polygon:  # pair-impair : les trous s'annulent
            for i in range(len(ring) - 1):
                (x1, y1), (x2, y2) = ring[i], ring[i + 1]
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    hit = not hit
    return hit


def bbox(polygons: list[list[Ring]]) -> tuple[float, float, float, float]:
    xs = [p[0] for polygon in polygons for ring in polygon for p in ring]
    ys = [p[1] for polygon in polygons for ring in polygon for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


# --- Contrôle HCP ---------------------------------------------------------------------

GML = "{http://www.opengis.net/gml}"


def hcp_polygons(path: Path) -> list[list[Ring]]:
    polygons = []
    for polygon in ET.parse(path).getroot().iter(f"{GML}Polygon"):
        rings = []
        for pos in polygon.iter(f"{GML}posList"):
            values = [float(v) for v in (pos.text or "").split()]
            rings.append([[values[i], values[i + 1]] for i in range(0, len(values), 2)])
        if rings:
            polygons.append(rings)
    return polygons


# Villes connues (lat, lon arrondies, coordonnées publiques) et territoire attendu.
TOWNS = [
    ("Tanger", "TNG-01", 35.7595, -5.8340), ("Asilah", "TNG-01", 35.4651, -6.0349),
    ("Fnideq", "TNG-02", 35.8497, -5.3576), ("M'diq", "TNG-02", 35.6858, -5.3253),
    ("Tétouan", "TNG-03", 35.5785, -5.3684), ("Ksar Sghir", "TNG-04", 35.8424, -5.5590),
    ("Larache", "TNG-05", 35.1932, -6.1557), ("Ksar El Kébir", "TNG-05", 35.0017, -5.9053),
    ("Ouezzane", "TNG-06", 34.7971, -5.5786), ("Chefchaouen", "TNG-07", 35.1688, -5.2636),
    ("Al Hoceïma", "TNG-08", 35.2517, -3.9372), ("Targuist", "TNG-08", 34.9386, -4.3168),
]


def town_check(features: list[dict]) -> dict:
    """Chaque ville doit tomber dans le territoire attendu, et dans aucun autre."""
    layers = {f["properties"]["territory_id"]: polygons_of(f["geometry"]) for f in features}
    results = []
    for name, expected, lat, lon in TOWNS:
        found = [tid for tid, polys in layers.items() if inside((lon, lat), polys)]
        results.append({"ville": name, "attendu": expected, "trouve": found, "ok": found == [expected]})
    return {"villes": len(results), "correctes": sum(r["ok"] for r in results), "detail": results}


def shift(polygons: list[list[Ring]], dx: float, dy: float) -> list[list[Ring]]:
    return [[[[x + dx, y + dy] for x, y in ring] for ring in polygon] for polygon in polygons]


def cross_check(features: list[dict], hcp_dir: Path, step: float = 0.01) -> dict:
    ours = {f["properties"]["territory_id"]: polygons_of(f["geometry"]) for f in features}
    hcp = {tid: hcp_polygons(hcp_dir / name) for name, tid in HCP_FILES.items()}
    # Les coordonnées extraites du géoserveur HCP présentent un décalage constant : on le
    # mesure (écart des emprises de la région) et on le retire avant de comparer les formes.
    ob = bbox([p for polys in ours.values() for p in polys])
    hb = bbox([p for polys in hcp.values() for p in polys])
    dx = round(((ob[0] + ob[2]) - (hb[0] + hb[2])) / 2, 4)
    dy = round(((ob[1] + ob[3]) - (hb[1] + hb[3])) / 2, 4)
    hcp = {tid: shift(polys, dx, dy) for tid, polys in hcp.items()}
    boxes = {tid: bbox(p) for tid, p in {**ours, **{f"h{k}": v for k, v in hcp.items()}}.items()}
    x0 = min(b[0] for b in boxes.values()); y0 = min(b[1] for b in boxes.values())
    x1 = max(b[2] for b in boxes.values()); y1 = max(b[3] for b in boxes.values())

    def classify(point, layers, prefix=""):
        for tid, polys in layers.items():
            b = boxes[prefix + tid]
            if b[0] <= point[0] <= b[2] and b[1] <= point[1] <= b[3] and inside(point, polys):
                return tid
        return None

    stats = {tid: {"both": 0, "ours": 0, "hcp": 0} for tid in ours}
    agree = total = 0
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            a, b = classify((x, y), ours), classify((x, y), hcp, "h")
            if a or b:
                total += 1
                agree += a == b
                if a: stats[a]["ours"] += 1
                if b: stats[b]["hcp"] += 1
                if a and a == b: stats[a]["both"] += 1
            x += step
        y += step
    per_territory = {
        tid: {
            "iou": round(s["both"] / (s["ours"] + s["hcp"] - s["both"]), 3),
            "area_km2_hcp": round(sum(area_km2({"type": "Polygon", "coordinates": p}) for p in hcp[tid])),
        }
        for tid, s in stats.items()
    }
    return {
        "reference": "Communes du RGPH, HCP « Maroc en carte » (rgphencartes.hcp.ma), via github.com/AmineAndam04/geomaroc-Raw-data",
        "decalage_hcp_corrige_deg": {"lon": dx, "lat": dy},
        "method": (f"Décalage constant des coordonnées HCP extraites mesuré sur l'emprise régionale et retiré ; "
                   f"grille de points tous les {step}° ; IoU = intersection / union des points."),
        "points": total,
        "label_agreement": round(agree / total, 3),
        "territories": per_territory,
    }


# --- Programme --------------------------------------------------------------------------

def build(source: Path, commit: str, hcp_dir: Path | None) -> dict:
    raw = source.read_bytes()
    topology = json.loads(raw)
    arcs = decode_arcs(topology)
    geometries = topology["objects"]["provinces"]["geometries"]
    by_iso = {g["id"]: g for g in geometries}

    missing = [iso for iso in ISO_TO_TERRITORY if iso not in by_iso]
    if missing:
        raise SystemExit(f"Codes ISO absents de la source : {missing}")

    features = []
    region_arcs: set[int] = set()
    for iso, (tid, name) in ISO_TO_TERRITORY.items():
        geometry = by_iso[iso]
        source_name = geometry.get("properties", {}).get("name", "")
        if normalize(name.split("-")[0]) not in normalize(source_name):
            raise SystemExit(f"{iso} : nom source « {source_name} » incohérent avec {name}")
        region_arcs |= arc_ids(geometry)
        geo = to_geojson_geometry(geometry, arcs)
        features.append({
            "type": "Feature",
            "properties": {"territory_id": tid, "territory_name": name, "iso_3166_2": iso,
                           "source_name": source_name, "area_km2": round(area_km2(geo))},
            "geometry": geo,
        })

    context = []
    for geometry in geometries:
        if geometry["id"] in ISO_TO_TERRITORY or not (arc_ids(geometry) & region_arcs):
            continue
        context.append({
            "type": "Feature",
            "properties": {"iso_3166_2": geometry["id"], "source_name": geometry.get("properties", {}).get("name", "")},
            "geometry": to_geojson_geometry(geometry, arcs),
        })

    collection = {
        "type": "FeatureCollection",
        "metadata": {
            "source_id": "MOROCCO-MAP-OSM-PROVINCES",
            "description": "Limites des 8 préfectures et provinces de Tanger-Tétouan-Al Hoceïma",
            "licence": "ODbL 1.0",
            "attribution": "© contributeurs OpenStreetMap, via morocco-map (yousfiSaad)",
            "source_amont": "OpenStreetMap (limites administratives), mises en forme par le dépôt morocco-map",
            "source_amont_url": "https://github.com/yousfiSaad/morocco-map",
            "fichier_source": "data/provinces.json",
            "commit_source": commit,
            "sha256_source": hashlib.sha256(raw).hexdigest(),
            "rattachement": "Code ISO 3166-2 de chaque province, contrôlé par le nom",
            "precision": "Quantification TopoJSON de la source : ≈ 0,0016° (≈ 150 m)",
            "avertissement": (
                "Limites issues d'OpenStreetMap. Elles peuvent différer à la marge des limites "
                "officielles du HCP. Usage : affichage cartographique uniquement."
            ),
            "date_construction": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "territoires": len(features),
        },
        "features": features,
        "context": {"type": "FeatureCollection", "features": context},
    }
    collection["metadata"]["controle_villes"] = town_check(features)
    if hcp_dir is not None:
        collection["metadata"]["controle_hcp"] = cross_check(features, hcp_dir)
    return collection


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, help="provinces.json du dépôt morocco-map")
    parser.add_argument("--commit", required=True, help="hash du commit du dépôt source")
    parser.add_argument("--hcp", type=Path, help="dossier des XML communaux HCP (contrôle croisé)")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)

    collection = build(args.source, args.commit, args.hcp)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{args.output} : {len(collection['features'])} territoires, {len(collection['context']['features'])} provinces de contexte")
    for f in collection["features"]:
        p = f["properties"]
        print(f"  {p['territory_id']}  {p['iso_3166_2']}  {p['territory_name']:<15} {p['area_km2']:>6} km²  ← {p['source_name']}")
    towns = collection["metadata"]["controle_villes"]
    print(f"Contrôle par villes : {towns['correctes']}/{towns['villes']} dans le bon territoire")
    check = collection["metadata"].get("controle_hcp")
    if check:
        print(f"Contrôle HCP (décalage retiré {check['decalage_hcp_corrige_deg']}) : "
              f"accord {check['label_agreement']:.1%} sur {check['points']} points")
        for tid, s in check["territories"].items():
            print(f"  {tid}  IoU {s['iou']:.3f}  surface HCP {s['area_km2_hcp']} km²")
    return 0 if towns["correctes"] == towns["villes"] else 1


if __name__ == "__main__":
    sys.exit(main())
