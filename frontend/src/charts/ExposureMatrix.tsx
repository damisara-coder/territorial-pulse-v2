import { cn } from "../lib/cn";
import { expColor, stepOf, textOnStep } from "../lib/colors";
import { formatNumber } from "../lib/format";
import { CALIBRATION_LABELS, calibrationKind, exposureOf, type CalibrationKind } from "../lib/stress";
import type { StressTest } from "../types/contracts";
import { TipRow, Tooltip, relativePoint, useTooltip } from "./Tooltip";
import { useElementWidth } from "./useElementWidth";

/** Hachures posées sur une valeur d'hypothèse d'analyste (la valeur reste lisible). */
export const HYPOTHESIS_HATCH = "repeating-linear-gradient(135deg, color-mix(in oklab, var(--color-paper) 55%, transparent) 0 2px, transparent 2px 7px)";

export function CalibrationBadge({ kind, short = false }: { kind: CalibrationKind; short?: boolean }) {
  const styles: Record<CalibrationKind, string> = {
    measured: "border-good/50 bg-good-wash text-good-text",
    proxy: "border-pulse/50 bg-pulse-wash text-pulse-strong",
    hypothesis: "border-fictive/50 bg-fictive/10 text-fictive-text",
    unknown: "border-line-strong text-ink-2",
  };
  const letters: Record<CalibrationKind, string> = { measured: "M", proxy: "P", hypothesis: "H", unknown: "?" };
  return (
    <span className={cn("inline-flex items-center gap-1 rounded-full border px-1.5 py-px text-[10px] font-medium whitespace-nowrap", styles[kind])} title={CALIBRATION_LABELS[kind]}>
      <span aria-hidden="true">{letters[kind]}</span>
      {!short && <span>{CALIBRATION_LABELS[kind]}</span>}
      {short && <span className="sr-only">{CALIBRATION_LABELS[kind]}</span>}
    </span>
  );
}

/**
 * Matrice territoires × canaux d'exposition (0 à 1, valeurs du moteur). Les colonnes portent le
 * statut de calibration ; une valeur d'hypothèse d'analyste est hachurée, un proxy mesuré non.
 * Une exposition de 0 est une valeur (aucune dépendance), pas une donnée manquante.
 */
export function ExposureMatrix({ stress, territories, focusId, onFocus }: { stress: StressTest; territories: { id: string; name: string }[]; focusId: string | null; onFocus: (id: string) => void }) {
  const { ref, width } = useElementWidth<HTMLDivElement>();
  const { tip, show, hide } = useTooltip();
  const channels = Object.entries(stress.channels);

  return (
    <div ref={ref} className="relative overflow-x-auto" onMouseLeave={hide}>
      <table className="w-full border-separate border-spacing-1 text-small">
        <caption className="sr-only">Exposition de chaque territoire aux canaux de transmission des chocs, de 0 à 1</caption>
        <thead>
          <tr>
            <th scope="col" className="sr-only">
              Territoire
            </th>
            {channels.map(([key, channel]) => (
              <th key={key} scope="col" className="min-w-20 px-1 pb-1 text-left align-bottom text-caption font-medium text-ink-2">
                <span className="block leading-tight">{channel.label}</span>
                <span className="mt-1 block">
                  <CalibrationBadge kind={calibrationKind(stress.calibration[key])} short />
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {territories.map((territory, rowIndex) => {
            const exposure = exposureOf(stress, territory.id);
            const focused = territory.id === focusId;
            return (
              <tr key={territory.id} className="animate-rise" style={{ animationDelay: `${rowIndex * 35}ms` }}>
                <th scope="row" className="pr-2 text-left font-normal whitespace-nowrap">
                  <button
                    type="button"
                    onClick={() => onFocus(territory.id)}
                    aria-pressed={focused}
                    className={cn("rounded-control px-2 py-1 text-small transition-colors", focused ? "bg-focus-wash font-semibold text-focus-strong" : "text-ink hover:bg-surface-2")}
                  >
                    {territory.name}
                  </button>
                </th>
                {channels.map(([key, channel]) => {
                  const value = exposure?.[key];
                  const kind = calibrationKind(stress.calibration[key]);
                  if (value === undefined) {
                    return (
                      <td key={key} className="bg-hatch-missing h-10 rounded-[6px] text-center text-caption text-ink-3">
                        n.m.
                      </td>
                    );
                  }
                  const step = stepOf(value, [0, 1]);
                  const content = (
                    <>
                      <p className="font-semibold text-ink">{territory.name}</p>
                      <p className="mb-1 text-caption text-ink-2">{channel.label}</p>
                      <TipRow label="Exposition" value={`${formatNumber(value, 2)} sur 1`} />
                      <p className={cn("mt-1 text-caption", kind === "hypothesis" ? "text-fictive-text" : "text-ink-2")}>
                        {CALIBRATION_LABELS[kind]}
                        {stress.calibration[key]?.source ? ` · ${stress.calibration[key]?.source}` : ""}
                      </p>
                    </>
                  );
                  const open = (event: { clientX?: number; clientY?: number; currentTarget: Element }) => {
                    const p = relativePoint(ref.current, event);
                    show(content, p.x, p.y);
                  };
                  return (
                    <td
                      key={key}
                      tabIndex={0}
                      onMouseMove={open}
                      onFocus={open}
                      onBlur={hide}
                      onClick={() => onFocus(territory.id)}
                      aria-label={`${territory.name}, ${channel.label} : ${formatNumber(value, 2)} (${CALIBRATION_LABELS[kind]})`}
                      className={cn(
                        "h-10 cursor-pointer rounded-[6px] px-2 text-center font-medium tabular-nums transition-transform duration-150 hover:scale-[1.05]",
                        focused && "shadow-[0_0_0_2px_var(--color-focus)]",
                      )}
                      style={{
                        backgroundColor: expColor(step),
                        backgroundImage: kind === "hypothesis" ? HYPOTHESIS_HATCH : undefined,
                        color: textOnStep(step, "exp"),
                      }}
                    >
                      {formatNumber(value, 2)}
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
