/**
 * Préparation des limites géographiques pour l'affichage avec d3-geo.
 *
 * Les fichiers GeoJSON (RFC 7946, ex. geoBoundaries) orientent les contours extérieurs dans
 * le sens inverse des aiguilles d'une montre ; d3-geo, qui travaille sur la sphère, attend
 * le sens horaire. Sans correction, un polygone serait dessiné comme « tout le reste du
 * globe ». On inverse donc l'ordre des sommets si nécessaire : aucune coordonnée n'est modifiée.
 */

type Ring = number[][];

/** Aire signée planaire (lon/lat, formule du lacet) : positive = sens trigonométrique (anti-horaire). */
export function signedArea(ring: Ring): number {
  let twice = 0;
  for (let i = 0; i < ring.length - 1; i++) {
    const [x1 = 0, y1 = 0] = ring[i] ?? [];
    const [x2 = 0, y2 = 0] = ring[i + 1] ?? [];
    twice += x1 * y2 - x2 * y1;
  }
  return twice / 2;
}

/** Contour extérieur en sens horaire, trous en sens anti-horaire (convention d3-geo). */
function rewindPolygon(rings: Ring[]): Ring[] {
  return rings.map((ring, index) => {
    const clockwise = signedArea(ring) < 0;
    const wantClockwise = index === 0;
    return clockwise === wantClockwise ? ring : [...ring].reverse();
  });
}

export function rewindGeometry<G extends { type: string; coordinates: unknown }>(geometry: G): G {
  if (geometry.type === "Polygon") {
    return { ...geometry, coordinates: rewindPolygon(geometry.coordinates as Ring[]) };
  }
  if (geometry.type === "MultiPolygon") {
    return { ...geometry, coordinates: (geometry.coordinates as Ring[][]).map(rewindPolygon) };
  }
  return geometry;
}

/**
 * Plus grand polygone d'une géométrie (par aire planaire de son contour extérieur) :
 * sert à placer l'étiquette d'un territoire sur sa partie principale, pas sur un îlot.
 */
export function largestPolygon<G extends { type: string; coordinates: unknown }>(
  geometry: G,
): { type: "Polygon"; coordinates: Ring[] } | null {
  const polygons = geometry.type === "Polygon" ? [geometry.coordinates as Ring[]] : geometry.type === "MultiPolygon" ? (geometry.coordinates as Ring[][]) : [];
  let best: Ring[] | null = null;
  let bestArea = -1;
  for (const polygon of polygons) {
    const area = Math.abs(signedArea(polygon[0] ?? []));
    if (area > bestArea) {
      best = polygon;
      bestArea = area;
    }
  }
  return best ? { type: "Polygon", coordinates: best } : null;
}

const NICE_KM = [1, 2, 5, 10, 20, 25, 50, 100, 200];

/**
 * Longueur « ronde » de la barre d'échelle : la plus grande valeur dont la barre ne dépasse
 * pas `maxPx` pixels, compte tenu du nombre de pixels par kilomètre à l'écran.
 */
export function niceScaleKm(pxPerKm: number, maxPx = 110): { km: number; px: number } | null {
  if (!Number.isFinite(pxPerKm) || pxPerKm <= 0) return null;
  const fitting = NICE_KM.filter((km) => km * pxPerKm <= maxPx);
  const km = fitting.at(-1) ?? NICE_KM[0] ?? 1;
  return { km, px: km * pxPerKm };
}

/** Kilomètres par degré de longitude à une latitude donnée (sphère, ≈ 111,32 km à l'équateur). */
export function kmPerLonDegree(latitude: number): number {
  return 111.32 * Math.cos((latitude * Math.PI) / 180);
}
