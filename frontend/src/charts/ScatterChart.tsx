import { scaleLinear, scaleSqrt } from "d3-scale";
import { symbol, symbolCircle, symbolDiamond, symbolSquare, symbolTriangle, type SymbolType } from "d3-shape";
import { formatNumber } from "../lib/format";
import type { PanelVariable } from "../lib/engine";
import type { DashboardResponse } from "../types/contracts";
import { TipRow, Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

/** Forme par profil : l'identité ne repose pas sur la couleur (au-delà de 3 catégories, la couleur ne suffit plus). */
const SHAPES: SymbolType[] = [symbolCircle, symbolSquare, symbolDiamond, symbolTriangle];

export function shapePath(index: number, area: number): string {
  return symbol(SHAPES[index % SHAPES.length] ?? symbolCircle, area)() ?? "";
}

export interface ReferenceLine {
  axis: "x" | "y";
  value: number;
  label: string;
}

interface ScatterChartProps {
  rows: DashboardResponse[];
  x: PanelVariable;
  y: PanelVariable;
  size: PanelVariable | null;
  /** Index de forme par profil. */
  profileIndex: Record<string, number>;
  /** Profils d'un seul territoire (repérés comme atypiques par le moteur). */
  uniqueProfiles: Set<string>;
  focusId: string | null;
  onFocus: (territoryId: string) => void;
  references?: ReferenceLine[];
}

const MARGIN = { top: 16, right: 24, bottom: 52, left: 64 };
const fmt = (variable: PanelVariable, value: number) => {
  const text = formatNumber(value, variable.fractionDigits) ?? "—";
  return variable.unit === "%" ? `${text}\u00a0%` : text;
};

/**
 * Nuage de points : deux variables réellement mesurées, taille = troisième variable.
 * Seuls les territoires mesurés sur les deux axes sont placés ; les autres sont listés.
 */
export function ScatterChart({ rows, x, y, size, profileIndex, uniqueProfiles, focusId, onFocus, references = [] }: ScatterChartProps) {
  const { ref, width } = useElementWidth<HTMLDivElement>();
  const { tip, show, hide } = useTooltip();
  const height = Math.max(300, Math.min(440, width * 0.62));

  const points = rows
    .map((row) => ({ row, x: x.read(row), y: y.read(row), s: size ? size.read(row) : null }))
    .filter((p): p is typeof p & { x: number; y: number } => p.x !== null && p.y !== null);
  const excluded = rows.filter((row) => x.read(row) === null || y.read(row) === null);

  const extent = (values: number[], extra: number[]) => {
    const all = [...values, ...extra];
    const min = Math.min(...all);
    const max = Math.max(...all);
    const pad = (max - min || Math.abs(max) || 1) * 0.08;
    return [min - pad, max + pad] as [number, number];
  };
  const xRefs = references.filter((r) => r.axis === "x").map((r) => r.value);
  const yRefs = references.filter((r) => r.axis === "y").map((r) => r.value);
  const xScale = scaleLinear()
    .domain(points.length ? extent(points.map((p) => p.x), xRefs) : [0, 1])
    .nice()
    .range([MARGIN.left, width - MARGIN.right]);
  const yScale = scaleLinear()
    .domain(points.length ? extent(points.map((p) => p.y), yRefs) : [0, 1])
    .nice()
    .range([height - MARGIN.bottom, MARGIN.top]);
  const sizes = points.map((p) => p.s).filter((v): v is number => v !== null);
  const rScale = scaleSqrt()
    .domain([0, sizes.length ? Math.max(...sizes) : 1])
    .range([5, 20]);

  return (
    <div
      ref={ref}
      className="relative"
      onMouseLeave={hide}
    >
      <svg width={width} height={height} role="img" aria-label={`${y.label} en fonction de ${x.label}`} className="block overflow-visible">
        {/* Grille et axes, discrets */}
        {yScale.ticks(5).map((tick) => (
          <g key={`y${tick}`} transform={`translate(0,${yScale(tick)})`}>
            <line x1={MARGIN.left} x2={width - MARGIN.right} stroke="var(--color-line)" />
            <text x={MARGIN.left - 8} dy="0.32em" textAnchor="end" className="fill-ink-3 text-[11px] tabular-nums">
              {formatNumber(tick, 0)}
            </text>
          </g>
        ))}
        {xScale.ticks(Math.max(3, Math.floor(width / 110))).map((tick) => (
          <g key={`x${tick}`} transform={`translate(${xScale(tick)},0)`}>
            <line y1={MARGIN.top} y2={height - MARGIN.bottom} stroke="var(--color-line)" strokeOpacity={0.5} />
            <text y={height - MARGIN.bottom + 18} textAnchor="middle" className="fill-ink-3 text-[11px] tabular-nums">
              {formatNumber(tick, 0)}
            </text>
          </g>
        ))}
        <text x={(MARGIN.left + width - MARGIN.right) / 2} y={height - 8} textAnchor="middle" className="fill-ink-2 text-[12px]">
          {x.label} ({x.unit})
        </text>
        <text transform={`translate(14,${(MARGIN.top + height - MARGIN.bottom) / 2}) rotate(-90)`} textAnchor="middle" className="fill-ink-2 text-[12px]">
          {y.label} ({y.unit})
        </text>

        {/* Repères fournis par le moteur (ex. Pulse Score régional) */}
        {references.map((reference) =>
          reference.axis === "y" ? (
            <g key={`ry${reference.label}`}>
              <line x1={MARGIN.left} x2={width - MARGIN.right} y1={yScale(reference.value)} y2={yScale(reference.value)} stroke="var(--color-pulse-strong)" strokeDasharray="4 4" strokeOpacity={0.7} />
              <text x={width - MARGIN.right} y={yScale(reference.value) - 6} textAnchor="end" className="fill-pulse-strong text-[11px]">
                {reference.label}
              </text>
            </g>
          ) : (
            <g key={`rx${reference.label}`}>
              <line y1={MARGIN.top} y2={height - MARGIN.bottom} x1={xScale(reference.value)} x2={xScale(reference.value)} stroke="var(--color-pulse-strong)" strokeDasharray="4 4" strokeOpacity={0.7} />
              <text x={xScale(reference.value) + 6} y={MARGIN.top + 10} className="fill-pulse-strong text-[11px]">
                {reference.label}
              </text>
            </g>
          ),
        )}

        {/* Points : les plus gros d'abord, pour que les petits restent visibles */}
        {[...points]
          .sort((a, b) => (b.s ?? 0) - (a.s ?? 0))
          .map((point) => {
            const id = point.row.territory.territory_id;
            const profile = point.row.analytics?.typology ?? null;
            const focused = id === focusId;
            const atypical = profile !== null && uniqueProfiles.has(profile);
            const radius = point.s === null ? 7 : rScale(point.s);
            const cx = xScale(point.x);
            const cy = yScale(point.y);
            const content = (
              <>
                <p className="mb-1 font-semibold text-ink">{point.row.territory.territory_name}</p>
                {profile && <p className="mb-1 text-caption text-ink-2">Profil : {profile}{atypical ? " (unique)" : ""}</p>}
                <TipRow label={x.label} value={fmt(x, point.x)} />
                <TipRow label={y.label} value={fmt(y, point.y)} />
                {size && <TipRow label={size.label} value={point.s === null ? "non mesuré" : fmt(size, point.s)} />}
              </>
            );
            const showTip = (event: { clientX?: number; clientY?: number; currentTarget: Element }) => {
              const p = relativePoint(ref.current, event);
              show(content, p.x, p.y);
            };
            return (
              <g
                key={id}
                transform={`translate(${cx},${cy})`}
                tabIndex={0}
                role="button"
                aria-label={`${point.row.territory.territory_name} : ${x.label} ${fmt(x, point.x)}, ${y.label} ${fmt(y, point.y)}`}
                className="cursor-pointer outline-none transition-transform duration-500"
                onClick={() => onFocus(id)}
                onMouseMove={showTip}
                onFocus={showTip}
                onBlur={hide}
              >
                <path
                  d={shapePath(profile ? profileIndex[profile] ?? 0 : 0, Math.PI * radius * radius)}
                  fill={focused ? "var(--color-focus)" : "var(--color-pulse)"}
                  fillOpacity={focused ? 0.95 : 0.7}
                  stroke={focused ? "var(--color-focus-strong)" : "var(--color-surface)"}
                  strokeWidth={2}
                  className="transition-[fill] duration-300"
                />
                {(focused || atypical) && (
                  <text y={-radius - 6} textAnchor="middle" className={focused ? "fill-focus-strong text-[12px] font-semibold" : "fill-ink-2 text-[11px]"}>
                    {point.row.territory.territory_name}
                  </text>
                )}
              </g>
            );
          })}
      </svg>
      <Tooltip tip={tip} width={width} />
      {excluded.length > 0 && (
        <p className="mt-2 text-caption text-ink-3">
          Non placés (valeur non mesurée sur un des axes) : {excluded.map((row) => row.territory.territory_name).join(", ")}.
        </p>
      )}
    </div>
  );
}
