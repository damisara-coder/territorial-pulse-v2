import { formatNumber } from "../lib/format";
import { TipRow, Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

export interface RadarAxis {
  key: string;
  label: string;
}

export interface RadarSeries {
  id: string;
  name: string;
  color: string;
  /** Une valeur par axe ; null = non mesuré (point creux, jamais placé au centre comme un zéro). */
  values: Array<number | null>;
}

interface RadarChartProps {
  axes: RadarAxis[];
  series: RadarSeries[];
  /** Même échelle pour tous les axes : un radar n'a de sens que pour des grandeurs comparables. */
  max: number;
  unit: string;
  format?: (value: number) => string;
}

/** Libellé d'axe sur `maxLines` lignes au plus (≈ `width` caractères par ligne). */
export function wrapLabel(label: string, width = 18, maxLines = 2): string[] {
  const lines: string[] = [];
  let current = "";
  for (const word of label.split(" ")) {
    if ((current + " " + word).trim().length > width && current) {
      lines.push(current);
      current = word;
    } else {
      current = `${current} ${word}`.trim();
    }
  }
  if (current) lines.push(current);
  if (lines.length <= maxLines) return lines;
  const kept = lines.slice(0, maxLines - 1);
  return [...kept, `${lines.slice(maxLines - 1).join(" ").slice(0, width - 1)}…`];
}

/** Profil de plusieurs territoires sur des axes de même unité (3 territoires au plus, couleurs validées). */
export function RadarChart({ axes, series, max, unit, format = (v) => formatNumber(v, 1) ?? "" }: RadarChartProps) {
  const { ref, width } = useElementWidth<HTMLDivElement>(420);
  const { tip, show, hide } = useTooltip();
  const size = Math.min(width, 540);
  const narrow = size < 420;
  // Sur mobile : libellés plus courts par ligne et plus petits, pour rester dans le cadre.
  const labelSpace = narrow ? 66 : 92;
  const wrapWidth = narrow ? 11 : 18;
  const radius = size / 2 - labelSpace;
  const cx = width / 2;
  const cy = size / 2;
  const angle = (i: number) => -Math.PI / 2 + (i * 2 * Math.PI) / axes.length;
  const point = (i: number, value: number) => {
    const r = (Math.max(0, Math.min(max, value)) / (max || 1)) * radius;
    return [cx + r * Math.cos(angle(i)), cy + r * Math.sin(angle(i))] as const;
  };
  const rings = [0.25, 0.5, 0.75, 1];

  return (
    <div
      ref={ref}
      className="relative"
      onMouseLeave={hide}
    >
      <svg width={width} height={size} role="img" aria-label={`Profil comparé sur ${axes.length} axes, en ${unit}`} className="block">
        {rings.map((ring) => (
          <polygon
            key={ring}
            points={axes.map((_, i) => point(i, ring * max).join(",")).join(" ")}
            fill="none"
            stroke="var(--color-line)"
            strokeDasharray={ring === 1 ? undefined : "2 4"}
          />
        ))}
        {/* Graduations le long de la bissectrice entre les deux premiers axes, à l'écart des libellés */}
        {rings.map((ring) => {
          const a = (angle(0) + angle(1)) / 2;
          return (
            <text key={`t${ring}`} x={cx + ring * radius * Math.cos(a) + 3} y={cy + ring * radius * Math.sin(a)} className="fill-ink-3 text-[10px] tabular-nums">
              {format(ring * max)}
            </text>
          );
        })}
        {axes.map((axis, i) => {
          const [x, y] = point(i, max);
          // point() borne les valeurs à max : le libellé est placé directement, juste au-delà de l'anneau extérieur.
          const lx = cx + (radius + 10) * Math.cos(angle(i));
          const ly = cy + (radius + 10) * Math.sin(angle(i));
          const anchor = Math.abs(lx - cx) < 4 ? "middle" : lx > cx ? "start" : "end";
          return (
            <g key={axis.key}>
              <line x1={cx} y1={cy} x2={x} y2={y} stroke="var(--color-line)" />
              <text x={lx} y={ly} textAnchor={anchor} className={narrow ? "fill-ink-2 text-[10px]" : "fill-ink-2 text-[11px]"}>
                {wrapLabel(axis.label, wrapWidth, narrow ? 3 : 2).map((line, li, lines) => (
                  <tspan key={li} x={lx} dy={li === 0 ? `${0.32 - (lines.length - 1) * 0.55}em` : "1.1em"}>
                    {line}
                  </tspan>
                ))}
                <title>{axis.label}</title>
              </text>
            </g>
          );
        })}
        {series.map((serie, seriesIndex) => {
          const measured = serie.values.map((v, i) => (v === null ? null : point(i, v)));
          const path = measured.filter((p): p is readonly [number, number] => p !== null);
          return (
            <g key={serie.id} className="animate-rise" style={{ animationDelay: `${seriesIndex * 120}ms` }}>
              {path.length >= 3 && (
                <polygon points={path.map((p) => p.join(",")).join(" ")} fill={serie.color} fillOpacity={0.14} stroke={serie.color} strokeWidth={2} strokeLinejoin="round" />
              )}
              {serie.values.map((value, i) => {
                const axis = axes[i];
                const [x, y] = value === null ? point(i, 0) : point(i, value);
                const content = (
                  <>
                    <p className="mb-1 font-semibold text-ink">{serie.name}</p>
                    <TipRow label={axis?.label ?? ""} value={value === null ? "non mesuré" : `${format(value)} ${unit}`} />
                  </>
                );
                const onShow = (event: { clientX?: number; clientY?: number; currentTarget: Element }) => {
                  const p = relativePoint(ref.current, event);
                  show(content, p.x, p.y);
                };
                return value === null ? null : (
                  <circle
                    key={axis?.key ?? i}
                    cx={x}
                    cy={y}
                    r={5}
                    fill={serie.color}
                    stroke="var(--color-surface)"
                    strokeWidth={2}
                    tabIndex={0}
                    className="cursor-pointer outline-none"
                    aria-label={`${serie.name}, ${axis?.label} : ${format(value)} ${unit}`}
                    onMouseMove={onShow}
                    onFocus={onShow}
                    onBlur={hide}
                  />
                );
              })}
            </g>
          );
        })}
      </svg>
      <Tooltip tip={tip} width={width} />
    </div>
  );
}
