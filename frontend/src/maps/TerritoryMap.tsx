import type { Feature, FeatureCollection, MultiPolygon, Polygon } from "geojson";
import { geoGraticule, geoMercator, geoPath } from "d3-geo";
import { select } from "d3-selection";
import "d3-transition";
import { zoom, zoomIdentity, type ZoomBehavior, type ZoomTransform } from "d3-zoom";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import { RankTrack } from "../charts/RankTrack";
import { Tooltip, relativePoint, useTooltip } from "../charts/Tooltip";
import { useElementWidth } from "../charts/useElementWidth";
import { PriorityBadge } from "../components/data/PriorityBadge";
import { Icon, type IconName } from "../components/ui/Icon";
import { formatCoverage } from "../lib/analytics";
import { cn } from "../lib/cn";
import { SEQ_STEPS, rampColor, seqColor, stepOf } from "../lib/colors";
import { formatRank, formatScore } from "../lib/format";
import { kmPerLonDegree, largestPolygon, niceScaleKm, rewindGeometry } from "../lib/geo";
import { lightDots, seededRandom } from "../lib/lightDots";
import { layerColor, layerStep, legendBounds, pulseLayer, type MapLayer } from "../lib/mapLayers";
import { motionDuration } from "../lib/motion";
import { byPriority } from "../lib/insights";
import { calloutEnd, labelBox, placeLabels } from "../lib/labels";
import type { DashboardResponse, GeoResponse } from "../types/contracts";

interface TerritoryMapProps {
  geo: GeoResponse;
  rows: DashboardResponse[];
  focusId: string | null;
  /**
   * Sélection explicite (paramètre ?t= de l'URL) : seul son changement déclenche le zoom
   * automatique, pas le territoire mis en avant par défaut au chargement.
   */
  selectedId?: string | null;
  /** Territoires retenus par le filtre global de profil ; les autres sont atténués. null = tous. */
  visibleIds?: ReadonlySet<string> | null;
  /** Hauteur imposée (plein écran) ; sinon proportionnelle à la largeur. */
  height?: number;
  onFocus: (territoryId: string) => void;
  onOpen: (territoryId: string) => void;
  /** Commandes facultatives affichées avec le zoom. */
  fullscreen?: { active: boolean; onToggle: () => void };
  panel?: { open: boolean; onToggle: () => void };
  /** Couche de couleur (Pulse Score par défaut) : résilience, perte, gain, exposition à un canal. */
  layer?: MapLayer;
  /**
   * Rendu « nuit » : fond quasi noir et halo autour de chaque territoire, d'autant plus
   * opaque que sa classe de valeur est haute. Le halo reprend la couleur et la classe de la
   * couche : il n'ajoute aucune information, il ne fait que la rendre lisible comme une image nocturne.
   */
  appearance?: "default" | "night";
}

type Props = { territory_id: string; territory_name?: string };
const PADDING = 24;
/** En dessous de cette surface à l'écran (px²), le nom est déporté hors du territoire. */
const LABEL_MIN_AREA = 2200;
const DOMAIN = [0, 100] as const;

/**
 * Carte choroplèthe des territoires selon le Pulse Score (rampe teal en 5 classes).
 * Limites servies par GET /api/geo/territories, dessinées telles quelles (seule l'orientation
 * des anneaux est adaptée à d3-geo). Provinces voisines en repère, sans données.
 * Zoom : boutons, Ctrl + molette, pincement à deux doigts ; glisser pour se déplacer.
 * Clic = focus (la carte se recentre sur le territoire si « Suivre la sélection » est actif) ;
 * double-clic ou Entrée = fiche du territoire.
 */
export function TerritoryMap({ geo, rows, focusId, selectedId = null, visibleIds = null, height: fixedHeight, onFocus, onOpen, fullscreen, panel, layer, appearance = "default" }: TerritoryMapProps) {
  const night = appearance === "night";
  const { ref, width } = useElementWidth<HTMLDivElement>(720);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const zoomRef = useRef<ZoomBehavior<SVGSVGElement, unknown> | null>(null);
  const [transform, setTransform] = useState<ZoomTransform>(zoomIdentity);
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [hint, setHint] = useState(false);
  const [follow, setFollow] = useState(true);
  /** Classe de score survolée ou verrouillée dans la légende. */
  const [legendHover, setLegendHover] = useState<number | null>(null);
  const [legendLock, setLegendLock] = useState<number | null>(null);
  const { tip, show, hide } = useTooltip();
  const k = transform.k;
  const height = fixedHeight ?? Math.round(Math.max(340, Math.min(560, width * 0.7)));

  const byId = useMemo(() => new Map(rows.map((row) => [row.territory.territory_id, row])), [rows]);
  const active = useMemo(() => layer ?? pulseLayer(rows), [layer, rows]);
  // Nouvelle couche : la mise en évidence d'une classe de la légende ne s'applique plus.
  useEffect(() => {
    setLegendLock(null);
    setLegendHover(null);
  }, [active.id]);
  const territories = useMemo(
    () =>
      ({
        type: "FeatureCollection",
        features: (geo.geojson?.features ?? []).map((feature) => ({ ...feature, geometry: rewindGeometry(feature.geometry) })),
      }) as unknown as FeatureCollection<Polygon | MultiPolygon, Props>,
    [geo.geojson],
  );
  const context = useMemo(
    () => (geo.context?.features ?? []).map((feature) => ({ ...feature, geometry: rewindGeometry(feature.geometry) }) as unknown as Feature<Polygon | MultiPolygon>),
    [geo.context],
  );

  const { path, projection } = useMemo(() => {
    const projection = geoMercator().fitExtent(
      [
        [PADDING, PADDING],
        [width - PADDING, height - PADDING],
      ],
      territories,
    );
    return { path: geoPath(projection), projection };
  }, [territories, width, height]);
  // Rendu nuit : points tirés une fois par jeu de données (géographiques), projetés à chaque redimensionnement.
  const dots = useMemo(() => (night ? lightDots(territories.features, (id) => active.value(id)) : []), [night, territories, active]);
  // Taille des points proportionnée à la largeur de la carte (mobile : points plus fins, même densité).
  const dotScale = Math.min(1, Math.max(0.5, width / 680));
  const projectedDots = useMemo(
    () =>
      dots.flatMap((dot) => {
        const point = projection([dot.lon, dot.lat]);
        return point ? [{ x: point[0], y: point[1], size: dot.size, u: dot.u, territoryId: dot.territoryId }] : [];
      }),
    [dots, projection],
  );

  const regionCenter = useMemo(() => path.centroid(territories), [path, territories]);
  const graticule = useMemo(() => geoGraticule().extent([[-8, 33.5], [-2, 37]]).step([0.5, 0.5])(), []);

  // Point d'étiquette (centre de la partie principale) et surface projetée de chaque territoire.
  const anchors = useMemo(
    () =>
      new Map(
        territories.features.map((feature) => {
          const main = largestPolygon(feature.geometry);
          const anchor = main ? path.centroid(main) : path.centroid(feature);
          return [feature.properties.territory_id, { anchor, area: path.area(feature) }] as const;
        }),
      ),
    [territories, path],
  );

  // Comportement de zoom ; réinitialisé quand la taille change (la projection est recalculée),
  // puis recadré sur le territoire en focus si « Suivre la sélection » est actif.
  /** Vrai une fois la carte cadrée sur une sélection : seul ce cadrage est rétabli après redimensionnement. */
  const framed = useRef(false);
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    let hintTimer: number | undefined;
    const behavior = zoom<SVGSVGElement, unknown>()
      .scaleExtent([1, 12])
      .translateExtent([
        [-width * 0.25, -height * 0.25],
        [width * 1.25, height * 1.25],
      ])
      // La molette seule fait défiler la page ; Ctrl (ou ⌘) + molette zoome. Un doigt fait
      // défiler la page sur mobile, deux doigts zooment et déplacent la carte.
      .filter((event: WheelEvent | MouseEvent | TouchEvent) => {
        if (event.type === "wheel") {
          const allowed = event.ctrlKey || event.metaKey;
          if (!allowed) {
            setHint(true);
            window.clearTimeout(hintTimer);
            hintTimer = window.setTimeout(() => setHint(false), 1400);
          }
          return allowed;
        }
        if (event.type.startsWith("touch")) return (event as TouchEvent).touches.length >= 2;
        return !(event as MouseEvent).ctrlKey && !(event as MouseEvent).button;
      })
      .on("zoom", (event: { transform: ZoomTransform }) => setTransform(event.transform));
    zoomRef.current = behavior;
    select(svg).call(behavior).on("dblclick.zoom", null);
    select(svg).call(behavior.transform, zoomIdentity);
    if (framed.current && follow && selectedId) zoomTo(selectedId);
    return () => {
      window.clearTimeout(hintTimer);
      select(svg).on(".zoom", null);
    };
  }, [width, height]);

  const run = (apply: (behavior: ZoomBehavior<SVGSVGElement, unknown>, svg: SVGSVGElement) => void) => {
    if (svgRef.current && zoomRef.current) apply(zoomRef.current, svgRef.current);
  };
  const zoomBy = (factor: number) => run((b, svg) => select(svg).transition().duration(motionDuration(420)).call(b.scaleBy, factor));
  const reset = () => {
    framed.current = false;
    run((b, svg) => select(svg).transition().duration(motionDuration(650)).call(b.transform, zoomIdentity));
  };

  /** Cadre le territoire : zoom borné pour garder ses voisins en vue. */
  const zoomTo = (id: string) => {
    const feature = territories.features.find((f) => f.properties.territory_id === id);
    if (!feature) return;
    const [[x0, y0], [x1, y1]] = path.bounds(feature);
    const scale = Math.max(1, Math.min(4, 0.62 / Math.max((x1 - x0) / width, (y1 - y0) / height)));
    const target = zoomIdentity
      .translate(width / 2, height / 2)
      .scale(scale)
      .translate(-(x0 + x1) / 2, -(y0 + y1) / 2);
    run((b, svg) => select(svg).transition().duration(motionDuration(850)).call(b.transform, target));
  };

  // Zoom automatique et animé quand la sélection explicite change (pas au premier affichage).
  const previousSelection = useRef<string | null>(selectedId);
  useEffect(() => {
    if (previousSelection.current === selectedId) return;
    previousSelection.current = selectedId;
    if (follow && selectedId) {
      framed.current = true;
      zoomTo(selectedId);
    }
  }, [selectedId]);

  // Barre d'échelle : pixels par kilomètre au centre de la carte, au zoom courant.
  const scaleBar = useMemo(() => {
    const center = projection.invert?.([width / 2, height / 2]);
    if (!center) return null;
    const [lon, lat] = center;
    const a = projection([lon, lat]);
    const b = projection([lon + 0.5, lat]);
    if (!a || !b) return null;
    return niceScaleKm(((b[0] - a[0]) * k) / (0.5 * kmPerLonDegree(lat)));
  }, [projection, width, height, k]);

  const stepFor = (id: string) => layerStep(active, active.value(id));
  const legendStep = legendLock ?? legendHover;
  const isDimmed = (id: string) => (visibleIds !== null && !visibleIds.has(id)) || (legendStep !== null && stepFor(id) !== legendStep);

  const focusFeature = territories.features.find((f) => f.properties.territory_id === focusId) ?? null;
  const hoverFeature = hoverId && hoverId !== focusId ? (territories.features.find((f) => f.properties.territory_id === hoverId) ?? null) : null;
  const focusAnchor = focusId ? anchors.get(focusId)?.anchor : undefined;

  // Étiquettes à l'écran, sans chevauchement (lib/labels).
  const placed = useMemo(() => {
    const candidates = territories.features.flatMap((feature) => {
      const id = feature.properties.territory_id;
      const info = anchors.get(id);
      if (!info || !Number.isFinite(info.anchor[0])) return [];
      const emphasized = id === focusId || id === hoverId;
      if (!emphasized && isDimmed(id)) return [];
      const name = byId.get(id)?.territory.territory_name ?? feature.properties.territory_name ?? id;
      const [x, y] = transform.apply(info.anchor);
      return [
        {
          id,
          x,
          y,
          width: name.length * 6.2 + 8,
          priority: id === focusId ? 1e9 : id === hoverId ? 1e8 : info.area,
          small: info.area * k * k < LABEL_MIN_AREA,
          direction: [x - transform.applyX(regionCenter[0]), y - transform.applyY(regionCenter[1])] as [number, number],
          required: emphasized,
        },
      ];
    });
    return placeLabels(candidates, { width, height });
  }, [territories, anchors, transform, focusId, hoverId, byId, width, height, regionCenter, visibleIds, legendStep, active]);

  const counts = useMemo(() => {
    const result = Array.from({ length: SEQ_STEPS }, () => 0);
    let missing = 0;
    let zero = 0;
    for (const feature of territories.features) {
      const step = stepFor(feature.properties.territory_id);
      if (step === null) missing += 1;
      else if (step === "zero") zero += 1;
      else result[step] = (result[step] ?? 0) + 1;
    }
    return { result, missing, zero };
  }, [territories, active]);

  const tooltipFor = (id: string, fallbackName: string): ReactNode => {
    const row = byId.get(id);
    const a = row?.analytics;
    const score = a?.pulse_score ?? null;
    const interval = row?.rank?.rank_interval;
    const total = row?.rank?.total ?? 0;
    const top = a ? byPriority(a.recommendations)[0] : undefined;
    const layerText = active.kind === "pulse" ? null : active.text(id);
    return (
      <div className="flex flex-col gap-2">
        <div>
          <p className="font-semibold text-ink">{row?.territory.territory_name ?? fallbackName}</p>
          {a?.typology && <p className="text-caption text-ink-3">{a.typology}</p>}
        </div>
        {active.kind !== "pulse" && (
          <div className="rounded-control border border-line bg-surface-2/60 px-2.5 py-1.5">
            <p className="text-caption text-ink-3">{active.title}</p>
            <p className="text-small font-semibold text-ink tabular-nums">
              {active.valueLabel} : {layerText ?? "non disponible"}
            </p>
            {active.hatched && <p className="text-caption text-fictive-text">Valeur d'hypothèse d'analyste</p>}
          </div>
        )}
        <div className="flex items-end justify-between gap-3">
          <p className="flex items-baseline gap-1">
            <span className="text-title font-semibold text-pulse-strong tabular-nums">{score === null ? "—" : formatScore(score)}</span>
            <span className="text-caption text-ink-3">/ 100</span>
          </p>
          {row?.rank && (
            <p className="text-right text-caption text-ink-2">
              <span className="font-semibold text-ink">{formatRank(row.rank.position)}</span> sur {total}
            </p>
          )}
        </div>
        {score !== null && (
          <div className="h-1.5 overflow-hidden rounded-full bg-surface-3" aria-hidden="true">
            <div className="h-full rounded-full" style={{ width: `${score}%`, backgroundColor: seqColor(stepOf(score, DOMAIN)) }} />
          </div>
        )}
        {interval && interval.length === 2 && total > 1 && (
          <div>
            <p className="mb-1 text-caption text-ink-3">
              {interval[0] === interval[1] ? "Rang stable quels que soient les poids" : `Rang possible selon les poids : ${interval[0]} à ${interval[1]}`}
            </p>
            <RankTrack position={row?.rank?.position ?? 0} interval={interval} total={total} />
          </div>
        )}
        {a && a.coverage !== null && (
          <p className={cn("text-caption", a.reliable === false ? "text-fictive-text" : "text-ink-2")}>
            {formatCoverage(a.coverage)} du poids de l'indice mesuré{a.reliable === false ? " · indice partiel" : ""}
          </p>
        )}
        {top && (
          <div className="border-t border-line pt-2">
            <div className="mb-1">
              <PriorityBadge priority={top.priority} />
            </div>
            <p className="text-caption text-ink">{top.title}</p>
          </div>
        )}
        <p className="text-caption text-ink-3">Clic : focus · double-clic : fiche</p>
      </div>
    );
  };

  const controls: { icon: IconName; label: string; onClick: () => void; pressed?: boolean; disabled?: boolean }[] = [
    { icon: "plus", label: "Zoom avant", onClick: () => zoomBy(1.6) },
    { icon: "minus", label: "Zoom arrière", onClick: () => zoomBy(1 / 1.6) },
    { icon: "reset", label: "Réinitialiser la vue", onClick: reset, disabled: k === 1 && transform.x === 0 && transform.y === 0 },
    { icon: "target", label: follow ? "Suivre la sélection : activé" : "Suivre la sélection : désactivé", onClick: () => setFollow((f) => !f), pressed: follow },
  ];
  if (fullscreen) controls.push({ icon: fullscreen.active ? "exitFullscreen" : "fullscreen", label: fullscreen.active ? "Quitter le plein écran" : "Plein écran", onClick: fullscreen.onToggle });
  if (panel) controls.push({ icon: "panel", label: panel.open ? "Masquer le panneau du territoire" : "Afficher le panneau du territoire", onClick: panel.onToggle, pressed: panel.open });

  return (
    <div className="flex flex-col gap-3">
      <div ref={ref} className="relative overflow-hidden rounded-control" onMouseLeave={hide}>
        <svg
          ref={svgRef}
          width={width}
          height={height}
          role="group"
          aria-label={`Carte des territoires de Tanger-Tétouan-Al Hoceïma : ${active.kind === "pulse" ? "Pulse Score" : active.title}`}
          className="map-canvas block cursor-grab touch-pan-y select-none active:cursor-grabbing"
        >
          <defs>
            <pattern id="map-missing" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(135)">
              <rect width="8" height="8" fill="var(--color-surface-2)" />
              <line x1="0" y1="0" x2="0" y2="8" stroke="var(--color-line-strong)" strokeWidth="3" />
            </pattern>
            <filter id="map-glow-teal" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur in="SourceGraphic" stdDeviation={4 / k} result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <filter id="map-glow-violet" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur in="SourceGraphic" stdDeviation={6 / k} result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
            <pattern id="map-hypothesis" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(135)">
              <line x1="0" y1="0" x2="0" y2="7" stroke="var(--color-paper)" strokeOpacity="0.55" strokeWidth="2" />
            </pattern>
            {/* Point lumineux du rendu nuit : cœur blanc chaud, halo doré qui s'éteint */}
            <radialGradient id="map-city-light">
              <stop offset="0%" stopColor="var(--color-citylight-core)" stopOpacity="1" />
              <stop offset="18%" stopColor="var(--color-citylight)" stopOpacity="0.85" />
              <stop offset="45%" stopColor="var(--color-citylight-glow)" stopOpacity="0.25" />
              <stop offset="100%" stopColor="var(--color-citylight-glow)" stopOpacity="0" />
            </radialGradient>
            <radialGradient id="map-vignette" cx="50%" cy="45%" r="70%">
              <stop offset="0%" stopColor="var(--color-pulse)" stopOpacity="0.07" />
              <stop offset="100%" stopColor="var(--color-paper)" stopOpacity="0" />
            </radialGradient>
          </defs>

          {night ? <rect width={width} height={height} fill="var(--color-night-sky)" /> : <rect width={width} height={height} fill="url(#map-vignette)" />}

          <g transform={transform.toString()}>
            <path d={path(graticule) ?? undefined} fill="none" stroke="var(--color-line)" strokeOpacity={night ? 0.45 : 1} strokeWidth={0.6 / k} strokeDasharray={`${2 / k} ${4 / k}`} />

            {/* Provinces voisines : repère géographique, sans données ni interaction */}
            <g aria-hidden="true" className="pointer-events-none">
              {context.map((feature, index) => (
                <path
                  key={index}
                  d={path(feature) ?? undefined}
                  fill={night ? "var(--color-night-land)" : "var(--color-surface-2)"}
                  fillOpacity={night ? 1 : 0.7}
                  stroke="var(--color-line-strong)"
                  strokeOpacity={night ? 0.6 : 1}
                  strokeWidth={0.6 / k}
                />
              ))}
            </g>

            {territories.features.map((feature, index) => {
              const id = feature.properties.territory_id;
              const row = byId.get(id);
              const score = row?.analytics?.pulse_score ?? null;
              const name = row?.territory.territory_name ?? feature.properties.territory_name ?? id;
              const onShow = (event: { clientX?: number; clientY?: number; currentTarget: Element }) => {
                const p = relativePoint(ref.current, event);
                setHoverId(id);
                show(tooltipFor(id, name), p.x, p.y);
              };
              return (
                <path
                  key={id}
                  d={path(feature) ?? undefined}
                  fill={night ? (active.value(id) === null ? "url(#map-missing)" : "var(--color-night-province)") : layerColor(active, active.value(id))}
                  fillOpacity={isDimmed(id) ? 0.2 : 1}
                  stroke={night ? "var(--color-line-strong)" : "var(--color-paper)"}
                  strokeWidth={1.1 / k}
                  strokeLinejoin="round"
                  tabIndex={0}
                  role="button"
                  aria-pressed={id === focusId}
                  aria-label={`${name} : ${active.kind === "pulse" ? `Pulse Score ${score === null ? "non disponible" : formatScore(score)}` : `${active.valueLabel} ${active.text(id) ?? "non disponible"}`}${row?.rank ? `, ${formatRank(row.rank.position)} sur ${row.rank.total}` : ""}`}
                  className="map-territory animate-fade cursor-pointer outline-none"
                  style={{ animationDelay: `${index * 70}ms` }}
                  onClick={() => onFocus(id)}
                  onDoubleClick={() => onOpen(id)}
                  onKeyDown={(event: { key: string; preventDefault: () => void }) => {
                    if (event.key === "Enter") onOpen(id);
                    if (event.key === " ") {
                      event.preventDefault();
                      onFocus(id);
                    }
                  }}
                  onMouseMove={onShow}
                  onMouseLeave={() => setHoverId(null)}
                  onFocus={onShow}
                  onBlur={() => {
                    setHoverId(null);
                    hide();
                  }}
                />
              );
            })}

            {/* Rendu nuit : points lumineux, densité ∝ radiance mesurée, position tirée au hasard dans la province */}
            {night && (
              <g aria-hidden="true" className="pointer-events-none" style={{ mixBlendMode: "screen" }} data-testid="map-light-dots">
                {projectedDots.map((dot, index) => (
                  <circle
                    key={index}
                    cx={dot.x}
                    cy={dot.y}
                    r={(2.4 * dotScale * dot.size) / Math.sqrt(k)}
                    fill="url(#map-city-light)"
                    opacity={isDimmed(dot.territoryId) ? 0.07 : (0.55 + 0.45 * dot.u) * dotIntensity(stepFor(dot.territoryId))}
                  />
                ))}
              </g>
            )}

            {/* Couche d'hypothèses : hachures par-dessus la couleur (la valeur reste lisible) */}
            {active.hatched && (
              <g aria-hidden="true" className="pointer-events-none">
                {territories.features.map((feature) => (
                  <path key={feature.properties.territory_id} d={path(feature) ?? undefined} fill="url(#map-hypothesis)" />
                ))}
              </g>
            )}

            {/* Survol : liseré teal lumineux, dessiné au-dessus des voisins */}
            {hoverFeature && (
              <path
                d={path(hoverFeature) ?? undefined}
                fill="none"
                stroke="var(--color-pulse-strong)"
                strokeWidth={1.8 / k}
                strokeLinejoin="round"
                filter="url(#map-glow-teal)"
                className="pointer-events-none animate-fade"
              />
            )}

            {/* Sélection : contour violet tracé à chaque changement de focus */}
            {focusFeature && (
              <path
                key={`focus-${focusId}`}
                d={path(focusFeature) ?? undefined}
                pathLength={1}
                fill="none"
                stroke="var(--color-focus-strong)"
                strokeWidth={2.6 / k}
                strokeLinejoin="round"
                filter="url(#map-glow-violet)"
                className="map-select-outline pointer-events-none"
              />
            )}
          </g>

          {/* Étiquettes et repères à taille constante, hors du groupe zoomé */}
          <g className="pointer-events-none" aria-hidden="true">
            {focusAnchor && Number.isFinite(focusAnchor[0]) && (
              <circle
                key={`ping-${focusId}`}
                cx={transform.applyX(focusAnchor[0])}
                cy={transform.applyY(focusAnchor[1])}
                r={22}
                fill="none"
                stroke="var(--color-focus-strong)"
                strokeWidth={1.5}
                className="map-ping"
              />
            )}
            {placed.map((label) => {
              const row = byId.get(label.id);
              const name = row?.territory.territory_name ?? label.id;
              const value = active.text(label.id);
              const [ex, ey] = calloutEnd(label.anchorX, label.anchorY, labelBox(label.x, label.y, name.length * 6.2 + 8));
              return (
                <g key={label.id} className="map-label-group">
                  {label.callout && (
                    <>
                      <line x1={label.anchorX} y1={label.anchorY} x2={ex} y2={ey} stroke="var(--color-ink-3)" strokeWidth={1} />
                      <circle cx={label.anchorX} cy={label.anchorY} r={2.5} fill="var(--color-ink)" />
                    </>
                  )}
                  <text x={label.x} y={label.y} textAnchor="middle" className="map-label">
                    <tspan x={label.x} dy={value !== null ? "-0.2em" : "0.32em"} className={label.id === focusId ? "fill-focus-strong font-semibold" : "fill-ink font-medium"}>
                      {name}
                    </tspan>
                    {value !== null && (
                      <tspan x={label.x} dy="1.15em" className="fill-ink-2 tabular-nums">
                        {value}
                      </tspan>
                    )}
                  </text>
                </g>
              );
            })}
          </g>

          {scaleBar && (
            <g transform={`translate(${PADDING - 8}, ${height - 18})`} aria-hidden="true" className="pointer-events-none">
              <rect x={0} y={-4} width={scaleBar.px} height={4} rx={1} fill="var(--color-ink-3)" />
              <rect x={0} y={-4} width={scaleBar.px / 2} height={4} rx={1} fill="var(--color-ink-2)" />
              <text x={scaleBar.px + 6} y={0} className="fill-ink-3 text-[10px] tabular-nums">
                {scaleBar.km} km
              </text>
            </g>
          )}
        </svg>

        <div className="absolute top-3 right-3 flex flex-col overflow-hidden rounded-control border border-line bg-surface/85 shadow-lg backdrop-blur" data-export-ignore role="toolbar" aria-label="Commandes de la carte" aria-orientation="vertical">
          {controls.map((control, index) => (
            <button
              key={control.icon}
              type="button"
              onClick={control.onClick}
              disabled={control.disabled}
              aria-label={control.label}
              aria-pressed={control.pressed}
              title={control.label}
              className={cn(
                "p-2 text-ink-2 transition-colors hover:bg-surface-3 hover:text-ink active:scale-95 disabled:opacity-40",
                index > 0 && "border-t border-line",
                control.pressed && "text-pulse-strong",
              )}
            >
              <Icon name={control.icon} />
            </button>
          ))}
        </div>

        <p
          className={`pointer-events-none absolute inset-x-0 top-3 mx-auto w-fit rounded-full border border-line bg-surface/90 px-3 py-1 text-caption text-ink-2 backdrop-blur transition-opacity duration-300 ${hint ? "opacity-100" : "opacity-0"}`}
          aria-hidden={!hint}
          data-export-ignore
        >
          Ctrl + molette pour zoomer · deux doigts sur mobile
        </p>

        <Tooltip tip={tip} width={width} height={height} wide />
      </div>

      <MapLegend
        night={night}
        layer={active}
        counts={counts.result}
        missing={counts.missing}
        zero={counts.zero}
        active={legendStep}
        locked={legendLock}
        onHover={setLegendHover}
        onLock={(step) => setLegendLock((current) => (current === step ? null : step))}
      />
    </div>
  );
}

const HATCH = "repeating-linear-gradient(135deg, color-mix(in oklab, var(--color-paper) 55%, transparent) 0 2px, transparent 2px 6px)";

/** Légende interactive : survol = met en évidence la classe, clic = la verrouille. */
function MapLegend({
  night,
  layer,
  counts,
  missing,
  zero,
  active,
  locked,
  onHover,
  onLock,
}: {
  night: boolean;
  layer: MapLayer;
  counts: number[];
  missing: number;
  zero: number;
  active: number | null;
  locked: number | null;
  onHover: (step: number | null) => void;
  onLock: (step: number) => void;
}) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <span className="text-caption text-ink-3">{layer.valueLabel}</span>
      <div className="flex flex-wrap gap-1" role="group" aria-label={`Classes de ${layer.valueLabel.toLowerCase()} : survolez ou cliquez pour mettre en évidence`}>
        {counts.map((count, step) => {
          const [lowValue, highValue] = legendBounds(layer, step);
          const low = layer.format(lowValue);
          const high = layer.format(highValue);
          return (
            <button
              key={step}
              type="button"
              aria-pressed={locked === step}
              disabled={count === 0}
              onMouseEnter={() => onHover(step)}
              onMouseLeave={() => onHover(null)}
              onFocus={() => onHover(step)}
              onBlur={() => onHover(null)}
              onClick={() => onLock(step)}
              title={`${count} territoire${count > 1 ? "s" : ""} entre ${low} et ${high}`}
              className={cn(
                "group flex flex-col items-center gap-1 rounded-control px-1.5 py-1 transition-all duration-200 disabled:cursor-default disabled:opacity-45",
                active === step ? "bg-surface-3" : "hover:bg-surface-2",
                locked === step && "ring-1 ring-pulse-strong",
              )}
            >
              {night ? (
                <DotSwatch step={step} share={legendShare(layer, step)} intensity={dotIntensity(step)} />
              ) : (
                <span
                  className="h-2.5 w-12 rounded-full transition-transform duration-200 group-hover:scale-y-125"
                  style={{ backgroundColor: rampColor(layer.ramp, step), backgroundImage: layer.hatched ? HATCH : undefined }}
                />
              )}
              <span className="text-caption text-ink-2 tabular-nums">
                {low}–{high}
                <span className="ml-1 text-ink-3">({count})</span>
              </span>
            </button>
          );
        })}
      </div>
      {zero > 0 && (
        <span className="flex items-center gap-1.5 text-caption text-ink-2">
          <span className="h-2.5 w-6 rounded-full bg-surface-3" /> aucune variation ({zero})
        </span>
      )}
      {missing > 0 && (
        <span className="flex items-center gap-1.5 text-caption text-ink-2">
          <span className="bg-hatch-missing h-2.5 w-6 rounded-full" /> non mesuré ({missing})
        </span>
      )}
      {layer.hatched && <span className="text-caption text-fictive-text">Hachures : valeurs d'hypothèse d'analyste</span>}
      {night && (
        <span className="max-w-[46ch] text-caption text-ink-3">
          Densité et éclat des points suivent la radiance moyenne mesurée ; les points sont répartis au hasard dans chaque province, leur
          position n'est pas celle des lumières réelles.
        </span>
      )}
      {locked !== null && (
        <button type="button" onClick={() => onLock(locked)} className="text-caption text-pulse-strong hover:underline">
          Tout afficher
        </button>
      )}
    </div>
  );
}

/**
 * Éclat des points selon la classe de la valeur (0–4) : la radiance est encodée par la densité
 * ET par l'éclat, comme sur une image satellite de nuit où une zone peu éclairée est aussi plus terne.
 */
function dotIntensity(step: number | "zero" | null): number {
  return typeof step === "number" ? 0.3 + 0.175 * step : 0;
}

/** Part (0–1) de la valeur centrale d'une classe par rapport au maximum du domaine. */
function legendShare(layer: MapLayer, step: number): number {
  const [low, high] = legendBounds(layer, step);
  const mid = layer.scale === "log" ? Math.sqrt(low * high) : (low + high) / 2;
  return layer.domain[1] > 0 ? Math.max(0, mid / layer.domain[1]) : 0;
}

/** Vignette de légende du rendu nuit : autant de points que la classe en mériterait sur la carte. */
function DotSwatch({ step, share, intensity }: { step: number; share: number; intensity: number }) {
  const random = seededRandom(step + 1);
  const count = Math.max(1, Math.round(26 * share));
  const dots = Array.from({ length: count }, () => ({ x: 2 + random() * 44, y: 2 + random() * 8, o: 0.55 + 0.45 * random() }));
  return (
    <svg width="48" height="12" viewBox="0 0 48 12" aria-hidden="true" className="overflow-hidden rounded-full" style={{ background: "var(--color-night-sky)" }}>
      <g style={{ mixBlendMode: "screen" }}>
        {dots.map((d, i) => (
          <circle key={i} cx={d.x} cy={d.y} r={2.2} fill="url(#legend-city-light)" opacity={d.o * intensity} />
        ))}
      </g>
      <defs>
        <radialGradient id="legend-city-light">
          <stop offset="0%" stopColor="var(--color-citylight-core)" stopOpacity="1" />
          <stop offset="30%" stopColor="var(--color-citylight)" stopOpacity="0.8" />
          <stop offset="100%" stopColor="var(--color-citylight-glow)" stopOpacity="0" />
        </radialGradient>
      </defs>
    </svg>
  );
}
