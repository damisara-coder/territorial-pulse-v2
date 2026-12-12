/**
 * Placement des étiquettes de la carte sans chevauchement (glouton, par priorité).
 *
 * Chaque territoire propose un point d'ancrage (centre de sa partie principale). Une étiquette
 * est posée sur son ancrage si la place est libre ; sinon, ou si le territoire est trop petit
 * à l'écran, elle est déportée à l'extérieur, reliée par un trait, en essayant plusieurs
 * directions. Une étiquette qui ne trouve aucune place est masquée (elle reste lisible au
 * survol et dans l'infobulle), sauf si elle est obligatoire (territoire sélectionné ou survolé).
 */

export interface LabelCandidate {
  id: string;
  /** Point d'ancrage à l'écran. */
  x: number;
  y: number;
  /** Largeur estimée du texte (px). */
  width: number;
  /** Plus grand = placé en premier. */
  priority: number;
  /** Territoire trop petit pour porter son nom : étiquette déportée d'emblée. */
  small: boolean;
  /** Direction préférée pour déporter l'étiquette (vecteur, normalisé ici). */
  direction: [number, number];
  /** Toujours affichée (sélection, survol), quitte à chevaucher. */
  required?: boolean;
}

export interface PlacedLabel {
  id: string;
  x: number;
  y: number;
  /** Ancrage d'origine, pour le trait de rappel. */
  anchorX: number;
  anchorY: number;
  callout: boolean;
}

export interface Box {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/** Hauteur d'une étiquette sur deux lignes (nom, score) autour de son point de référence. */
export const LABEL_ABOVE = 13;
export const LABEL_BELOW = 17;
const GAP = 3;

export function labelBox(x: number, y: number, width: number): Box {
  return { left: x - width / 2, top: y - LABEL_ABOVE, right: x + width / 2, bottom: y + LABEL_BELOW };
}

function overlaps(a: Box, b: Box): boolean {
  return a.left < b.right + GAP && b.left < a.right + GAP && a.top < b.bottom + GAP && b.top < a.bottom + GAP;
}

function rotate([dx, dy]: [number, number], degrees: number): [number, number] {
  const r = (degrees * Math.PI) / 180;
  return [dx * Math.cos(r) - dy * Math.sin(r), dx * Math.sin(r) + dy * Math.cos(r)];
}

export function placeLabels(
  candidates: LabelCandidate[],
  bounds: { width: number; height: number },
  options: { callout?: number; obstacles?: Box[] } = {},
): PlacedLabel[] {
  const callout = options.callout ?? 52;
  const placed: PlacedLabel[] = [];
  const taken: Box[] = [...(options.obstacles ?? [])];
  const inside = (box: Box) => box.left >= 4 && box.top >= 4 && box.right <= bounds.width - 4 && box.bottom <= bounds.height - 4;

  const ordered = [...candidates].sort((a, b) => Number(b.required ?? false) - Number(a.required ?? false) || b.priority - a.priority);
  for (const label of ordered) {
    const norm = Math.hypot(label.direction[0], label.direction[1]) || 1;
    const base: [number, number] = norm === 0 ? [0, -1] : [label.direction[0] / norm, label.direction[1] / norm];
    const positions: { x: number; y: number; callout: boolean }[] = label.small ? [] : [{ x: label.x, y: label.y, callout: false }];
    for (const distance of [callout, callout * 1.6]) {
      for (const angle of [0, 35, -35, 70, -70, 110, -110, 180]) {
        const [dx, dy] = rotate(base, angle);
        positions.push({ x: label.x + dx * distance, y: label.y + dy * distance, callout: true });
      }
    }
    // Positions de secours, essayées en dernier (les placements qui réussissaient ne changent pas) :
    // directions perpendiculaires et arrière, puis plus loin, pour les points collés à un bord.
    for (const distance of [callout, callout * 1.6, callout * 2.4]) {
      for (const angle of distance === callout * 2.4 ? [0, 35, -35, 70, -70, 90, -90, 110, -110, 145, -145, 180] : [90, -90, 145, -145]) {
        const [dx, dy] = rotate(base, angle);
        positions.push({ x: label.x + dx * distance, y: label.y + dy * distance, callout: true });
      }
    }
    const free = positions.find((p) => {
      const box = labelBox(p.x, p.y, label.width);
      return inside(box) && !taken.some((other) => overlaps(box, other));
    });
    const chosen = free ?? (label.required ? positions.find((p) => inside(labelBox(p.x, p.y, label.width))) ?? positions[0] : undefined);
    if (!chosen) continue;
    taken.push(labelBox(chosen.x, chosen.y, label.width));
    placed.push({ id: label.id, x: chosen.x, y: chosen.y, anchorX: label.x, anchorY: label.y, callout: chosen.callout });
  }
  return placed;
}

/** Point où le segment ancrage → centre de l'étiquette sort de la boîte (fin du trait de rappel). */
export function calloutEnd(anchorX: number, anchorY: number, box: Box): [number, number] {
  const cx = (box.left + box.right) / 2;
  const cy = (box.top + box.bottom) / 2;
  const dx = anchorX - cx;
  const dy = anchorY - cy;
  if (dx === 0 && dy === 0) return [cx, cy];
  const tx = dx === 0 ? Infinity : (box.right - box.left) / 2 / Math.abs(dx);
  const ty = dy === 0 ? Infinity : (box.bottom - box.top) / 2 / Math.abs(dy);
  const t = Math.min(tx, ty, 1);
  return [cx + dx * t, cy + dy * t];
}
