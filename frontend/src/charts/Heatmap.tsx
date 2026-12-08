import { cn } from "../lib/cn";
import { expColor, seqColor, stepBounds, stepOf, textOnStep } from "../lib/colors";
import { formatNumber } from "../lib/format";
import type { Matrix } from "../lib/engine";
import { TipRow, Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

interface HeatmapProps {
  matrix: Matrix;
  /** seq : score 0–100 (teal) ; exp : perte de points (violet, intensité = ampleur de la perte). */
  ramp: "seq" | "exp";
  domain: readonly [number, number];
  /** Valeur → intensité (ex. ampleur d'une perte : valeur absolue). */
  intensity?: (value: number) => number;
  format: (value: number) => string;
  valueLabel: string;
  focusId: string | null;
  onFocus: (territoryId: string) => void;
}

/**
 * Matrice territoires × colonnes. Chaque case porte sa valeur écrite (la couleur ne la
 * remplace pas) ; une valeur non mesurée est hachurée « n.m. », jamais colorée comme zéro.
 */
export function Heatmap({ matrix, ramp, domain, intensity = (v) => v, format, valueLabel, focusId, onFocus }: HeatmapProps) {
  const { ref, width } = useElementWidth<HTMLDivElement>();
  const { tip, show, hide } = useTooltip();
  const color = ramp === "seq" ? seqColor : expColor;

  return (
    <div
      ref={ref}
      className="relative overflow-x-auto"
      onMouseLeave={hide}
    >
      <table className="w-full border-separate border-spacing-1 text-small">
        <caption className="sr-only">
          {valueLabel} par territoire et par {ramp === "seq" ? "composante" : "scénario"}
        </caption>
        <thead>
          <tr>
            <th scope="col" className="sr-only">
              Territoire
            </th>
            {matrix.columns.map((column) => (
              <th key={column.key} scope="col" className="min-w-20 px-1 pb-1 text-left align-bottom text-caption font-medium text-ink-2">
                <span className="block leading-tight">{column.label}</span>
                {column.note && <span className="block text-ink-3">{column.note}</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.rows.map((row, rowIndex) => {
            const focused = row.territoryId === focusId;
            return (
              <tr key={row.territoryId} className="animate-rise" style={{ animationDelay: `${rowIndex * 40}ms` }}>
                <th scope="row" className="pr-2 text-left font-normal whitespace-nowrap">
                  <button
                    type="button"
                    onClick={() => onFocus(row.territoryId)}
                    aria-pressed={focused}
                    className={cn(
                      "rounded-control px-2 py-1 text-small transition-colors",
                      focused ? "bg-focus-wash font-semibold text-focus-strong" : "text-ink hover:bg-surface-2",
                    )}
                  >
                    {row.territoryName}
                  </button>
                </th>
                {row.values.map((value, columnIndex) => {
                  const column = matrix.columns[columnIndex];
                  const step = value === null ? null : stepOf(intensity(value), domain);
                  const tipContent = (
                    <>
                      <p className="mb-1 font-semibold text-ink">{row.territoryName}</p>
                      <p className="mb-1 text-caption text-ink-2">{column?.label}</p>
                      <TipRow label={valueLabel} value={value === null ? "non mesuré" : format(value)} />
                    </>
                  );
                  return (
                    <td
                      key={column?.key ?? columnIndex}
                      tabIndex={0}
                      onMouseMove={(event) => {
                        const point = relativePoint(ref.current, event);
                        show(tipContent, point.x, point.y);
                      }}
                      onFocus={(event) => {
                        const point = relativePoint(ref.current, event);
                        show(tipContent, point.x, point.y);
                      }}
                      onBlur={hide}
                      onClick={() => onFocus(row.territoryId)}
                      className={cn(
                        "h-10 cursor-pointer rounded-[6px] px-2 text-center font-medium tabular-nums transition-[box-shadow,transform] duration-150 hover:scale-[1.04]",
                        step === null && "bg-hatch-missing text-caption text-ink-3",
                        focused && "shadow-[0_0_0_2px_var(--color-focus)]",
                      )}
                      style={step === null ? undefined : { backgroundColor: color(step), color: textOnStep(step, ramp) }}
                      aria-label={`${row.territoryName}, ${column?.label} : ${value === null ? "non mesuré" : format(value)}`}
                    >
                      {value === null ? "n.m." : format(value)}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
      <Tooltip tip={tip} width={width} />
    </div>
  );
}

/** Légende d'une rampe en 5 classes, avec bornes et case « non mesuré ». */
export function RampLegend({ ramp, domain, format, label }: { ramp: "seq" | "exp"; domain: readonly [number, number]; format?: (value: number) => string; label: string }) {
  const color = ramp === "seq" ? seqColor : expColor;
  const fmt = format ?? ((value: number) => formatNumber(value, 0) ?? "");
  return (
    <div className="flex flex-wrap items-center gap-3">
      <span>{label}</span>
      <span className="flex items-center gap-0.5">
        {[0, 1, 2, 3, 4].map((step) => {
          const [low, high] = stepBounds(step, domain);
          return (
            <span key={step} className="flex flex-col items-center gap-0.5">
              <span className="h-2.5 w-9 rounded-sm" style={{ backgroundColor: color(step) }} />
              <span className="tabular-nums text-ink-3">
                {fmt(low)}–{fmt(high)}
              </span>
            </span>
          );
        })}
      </span>
      <span className="flex items-center gap-1.5">
        <span className="bg-hatch-missing h-2.5 w-6 rounded-sm" />
        non mesuré
      </span>
    </div>
  );
}
