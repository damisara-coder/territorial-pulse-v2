import { scaleLinear } from "d3-scale";

import { cn } from "../lib/cn";
import { seqColor, stepOf } from "../lib/colors";
import { formatNumber } from "../lib/format";
import { calloutEnd, labelBox, placeLabels, type Box } from "../lib/labels";
import { signedPoints, type ResilienceEntry } from "../lib/stress";
import { TipRow, Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

/** Classement de résilience (barres horizontales animées, 0–100 relatif au panel). */
export function ResilienceBars({ entries, focusId, onFocus }: { entries: ResilienceEntry[]; focusId: string | null; onFocus: (id: string) => void }) {
  const { ref, width } = useElementWidth<HTMLDivElement>();
  const { tip, show, hide } = useTooltip();
  return (
    <div ref={ref} className="relative" onMouseLeave={hide}>
      <ol className="flex flex-col gap-1.5">
        {entries.map((entry, index) => {
          const focused = entry.id === focusId;
          const content = (
            <>
              <p className="font-semibold text-ink">{entry.name}</p>
              <p className="mb-1 text-caption text-ink-2">{entry.profile}</p>
              <TipRow label="Résilience (relative)" value={`${formatNumber(entry.resilience, 1)} / 100`} />
              <TipRow label="Perte moyenne" value={signedPoints(entry.meanLoss)} />
              <TipRow label="Pire scénario" value={`${entry.worstLabel} (${signedPoints(entry.worstLoss)})`} />
              <p className="mt-1 text-caption text-ink-3">100 = plus petite perte moyenne du panel, 0 = plus grande.</p>
            </>
          );
          return (
            <li key={entry.id}>
              <button
                type="button"
                onClick={() => onFocus(entry.id)}
                onMouseMove={(event) => {
                  const p = relativePoint(ref.current, event);
                  show(content, p.x, p.y);
                }}
                onFocus={(event) => {
                  const p = relativePoint(ref.current, event);
                  show(content, p.x, p.y);
                }}
                onBlur={hide}
                aria-pressed={focused}
                aria-label={`${index + 1}. ${entry.name} : résilience ${formatNumber(entry.resilience, 1)} sur 100, ${entry.profile}`}
                className={cn("grid w-full grid-cols-[1.5rem_minmax(0,9rem)_minmax(0,1fr)_3.5rem] items-center gap-3 rounded-control px-1 py-1.5 text-left transition-colors hover:bg-surface-2", focused && "bg-focus-wash")}
              >
                <span className="text-caption text-ink-3 tabular-nums">{index + 1}</span>
                <span className="min-w-0">
                  <span className={cn("block truncate text-small", focused ? "font-semibold text-focus-strong" : "text-ink")}>{entry.name}</span>
                  <span className="block truncate text-caption text-ink-3">{entry.profile}</span>
                </span>
                <span className="h-3 overflow-hidden rounded-full bg-surface-3" aria-hidden="true">
                  <span
                    className="bar-grow block h-full rounded-full"
                    style={{ width: `${Math.max(entry.resilience, 1.2)}%`, backgroundColor: seqColor(stepOf(entry.resilience, [0, 100])), animationDelay: `${index * 60}ms` }}
                  />
                </span>
                <span className="text-right text-small font-semibold text-ink tabular-nums">{formatNumber(entry.resilience, 1)}</span>
              </button>
            </li>
          );
        })}
      </ol>
      <Tooltip tip={tip} width={width} />
    </div>
  );
}

export interface QuadrantPoint {
  id: string;
  name: string;
  pulse: number;
  resilience: number;
  profile: string;
}

const MARGIN = { top: 18, right: 22, bottom: 44, left: 60 };

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? (sorted[mid] ?? 0) : ((sorted[mid - 1] ?? 0) + (sorted[mid] ?? 0)) / 2;
}

/**
 * Pulse Score × résilience. Les lignes pointillées sont les médianes du panel, seuils utilisés
 * par le moteur pour attribuer les quatre profils (« Fort et résilient »…). Chaque point est
 * nommé ; le profil affiché est celui du moteur.
 */
export function ProfileQuadrant({ points, focusId, onFocus }: { points: QuadrantPoint[]; focusId: string | null; onFocus: (id: string) => void }) {
  const { ref, width } = useElementWidth<HTMLDivElement>(560);
  const { tip, show, hide } = useTooltip();
  const height = Math.max(300, Math.min(420, width * 0.62));
  const x = scaleLinear().domain([0, 100]).range([MARGIN.left, width - MARGIN.right]);
  const y = scaleLinear().domain([0, 100]).range([height - MARGIN.bottom, MARGIN.top]);
  const mx = median(points.map((p) => p.pulse));
  const my = median(points.map((p) => p.resilience));
  const corners = [
    { label: "Fort et résilient", x: width - MARGIN.right - 6, y: MARGIN.top + 12, anchor: "end" as const },
    { label: "Fragile mais abrité", x: MARGIN.left + 6, y: MARGIN.top + 12, anchor: "start" as const },
    { label: "Fort mais exposé", x: width - MARGIN.right - 6, y: height - MARGIN.bottom - 8, anchor: "end" as const },
    { label: "Double vulnérabilité", x: MARGIN.left + 6, y: height - MARGIN.bottom - 8, anchor: "start" as const },
  ];

  // Noms placés sans chevauchement (lib/labels) : points et libellés de quadrants sont des obstacles.
  const obstacles: Box[] = [
    ...points.map((p) => ({ left: x(p.pulse) - 7, right: x(p.pulse) + 7, top: y(p.resilience) - 7, bottom: y(p.resilience) + 7 })),
    ...corners.map((c) => {
      const w = c.label.length * 6.4;
      const left = c.anchor === "end" ? c.x - w : c.x;
      return { left, right: left + w, top: c.y - 11, bottom: c.y + 3 };
    }),
  ];
  const placed = placeLabels(
    points.map((p) => {
      const w = p.name.length * 6.2 + 8;
      // Étiquette à droite du point, ou à gauche si elle déborderait du graphique.
      const left = x(p.pulse) + w + 13 > width - 4;
      return {
        id: p.id,
        x: left ? x(p.pulse) - w / 2 - 9 : x(p.pulse) + w / 2 + 9,
        y: y(p.resilience) - 4,
        width: w,
        priority: p.id === focusId ? 10 : 1,
        small: false,
        direction: (left ? [-1, 0] : [1, 0]) as [number, number],
        required: true,
      };
    }),
    { width, height: height - MARGIN.bottom + 10 },
    { callout: 34, obstacles },
  ).map((label, i) => ({ ...label, anchorX: x(points.find((p) => p.id === label.id)?.pulse ?? 0), anchorY: y(points.find((p) => p.id === label.id)?.resilience ?? 0), i }));

  return (
    <div ref={ref} className="relative" onMouseLeave={hide}>
      <svg width={width} height={height} role="img" aria-label="Pulse Score et résilience des territoires, avec les quatre profils du moteur" className="block">
        {[0, 25, 50, 75, 100].map((t) => (
          <g key={t}>
            <line x1={x(t)} x2={x(t)} y1={MARGIN.top} y2={height - MARGIN.bottom} stroke="var(--color-line)" />
            <line x1={MARGIN.left} x2={width - MARGIN.right} y1={y(t)} y2={y(t)} stroke="var(--color-line)" />
            <text x={x(t)} y={height - MARGIN.bottom + 16} textAnchor="middle" className="fill-ink-3 text-[10px] tabular-nums">
              {t}
            </text>
            <text x={MARGIN.left - 8} y={y(t)} dy="0.32em" textAnchor="end" className="fill-ink-3 text-[10px] tabular-nums">
              {t}
            </text>
          </g>
        ))}
        <line x1={x(mx)} x2={x(mx)} y1={MARGIN.top} y2={height - MARGIN.bottom} stroke="var(--color-control)" strokeDasharray="4 4" />
        <line x1={MARGIN.left} x2={width - MARGIN.right} y1={y(my)} y2={y(my)} stroke="var(--color-control)" strokeDasharray="4 4" />
        {corners.map((c) => (
          <text key={c.label} x={c.x} y={c.y} textAnchor={c.anchor} className="fill-ink-3 text-[11px] font-medium">
            {c.label}
          </text>
        ))}
        <text x={(MARGIN.left + width - MARGIN.right) / 2} y={height - 8} textAnchor="middle" className="fill-ink-2 text-[11px]">
          Pulse Score (sur 100)
        </text>
        <text transform={`translate(16, ${(MARGIN.top + height - MARGIN.bottom) / 2}) rotate(-90)`} textAnchor="middle" className="fill-ink-2 text-[11px]">
          Résilience relative (sur 100)
        </text>
        {placed.map((label) => {
          const p = points.find((pt) => pt.id === label.id);
          if (!p) return null;
          const focused = p.id === focusId;
          const box = labelBox(label.x, label.y, p.name.length * 6.2 + 8);
          const [ex, ey] = calloutEnd(label.anchorX, label.anchorY, box);
          return (
            <g key={`l-${p.id}`} className="pointer-events-none" aria-hidden="true">
              {label.callout && <line x1={label.anchorX} y1={label.anchorY} x2={ex} y2={ey} stroke="var(--color-ink-3)" strokeWidth={1} />}
              <text x={label.x} y={label.y + 4} textAnchor="middle" className={cn("text-[11px]", focused ? "fill-focus-strong font-semibold" : "fill-ink")} style={{ paintOrder: "stroke", stroke: "var(--color-paper)", strokeWidth: 3 }}>
                {p.name}
              </text>
            </g>
          );
        })}
        {points.map((p, index) => {
          const focused = p.id === focusId;
          const content = (
            <>
              <p className="font-semibold text-ink">{p.name}</p>
              <p className="mb-1 text-caption text-ink-2">{p.profile}</p>
              <TipRow label="Pulse Score" value={formatNumber(p.pulse, 1)} />
              <TipRow label="Résilience" value={formatNumber(p.resilience, 1)} />
            </>
          );
          return (
            <g
              key={p.id}
              transform={`translate(${x(p.pulse)}, ${y(p.resilience)})`}
              tabIndex={0}
              role="button"
              aria-label={`${p.name} : Pulse Score ${formatNumber(p.pulse, 1)}, résilience ${formatNumber(p.resilience, 1)}, ${p.profile}`}
              className="animate-fade cursor-pointer outline-none"
              style={{ animationDelay: `${index * 60}ms` }}
              onClick={() => onFocus(p.id)}
              onMouseMove={(event) => {
                const pt = relativePoint(ref.current, event);
                show(content, pt.x, pt.y);
              }}
              onFocus={(event) => {
                const pt = relativePoint(ref.current, event);
                show(content, pt.x, pt.y);
              }}
              onBlur={hide}
            >
              <circle r={focused ? 8 : 6} fill={focused ? "var(--color-focus)" : "var(--color-pulse-strong)"} stroke="var(--color-paper)" strokeWidth={2} className="transition-all duration-300" />
            </g>
          );
        })}
      </svg>
      <Tooltip tip={tip} width={width} />
    </div>
  );
}
