import { Link } from "react-router";

import { CalibrationBadge } from "../../charts/ExposureMatrix";
import { cn } from "../../lib/cn";
import { formatNumber, formatRank } from "../../lib/format";
import { CALIBRATION_LABELS, calibrationKind, consequence, mostAffected, shockedIndicators, signedPercent, signedPoints, type ScenarioView } from "../../lib/stress";
import type { EngineIndicator, StressTest } from "../../types/contracts";
import { Icon } from "../ui/Icon";

/** Avertissement affiché en permanence avec les résultats du crash-test. */
export const STRESS_WARNING = "Les scénarios sont des simulations de stress et ne constituent pas des prévisions.";

export function StressWarning({ className }: { className?: string }) {
  return (
    <p role="note" className={cn("flex items-start gap-2 rounded-control border border-fictive/50 bg-fictive-wash px-3 py-2 text-small text-fictive-text", className)}>
      <Icon name="info" className="mt-0.5 size-4 shrink-0" />
      <span>
        <strong className="font-semibold">{STRESS_WARNING}</strong> Ils montrent ce que deviendrait le Pulse Score si un choc se produisait, avec des expositions et des élasticités en grande partie
        posées par hypothèse.
      </span>
    </p>
  );
}

function indicatorInfo(indicators: EngineIndicator[] | undefined, key: string) {
  const found = indicators?.find((i) => i.key === key);
  return { label: found?.label ?? key, direction: found?.direction ?? null, interpretation: found?.interpretation ?? null };
}

// ---------------------------------------------------------------- cartes de scénarios

export function ScenarioCard({
  view,
  selected,
  onSelect,
  index,
}: {
  view: ScenarioView;
  selected: boolean;
  onSelect: () => void;
  index: number;
}) {
  const top = mostAffected(view, 3);
  const touched = view.rows.filter((r) => r.delta !== 0).length;
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={selected}
      className={cn(
        "card lift animate-rise flex h-full flex-col gap-3 p-4 text-left",
        selected && "ring-2 ring-focus",
        view.positive ? "border-pulse/40" : "border-critical/30",
      )}
      style={{ animationDelay: `${index * 60}ms`, boxShadow: `inset 0 3px 0 ${view.positive ? "var(--color-pulse-strong)" : "var(--color-loss-3)"}` }}
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="text-small font-semibold text-ink">{view.label}</h3>
        <span
          className={cn(
            "shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium",
            view.positive ? "bg-pulse-wash text-pulse-strong" : "bg-critical-wash text-critical-text",
          )}
        >
          {view.positive ? "Favorable" : "Crise"}
        </span>
      </div>
      <p className="text-caption text-ink-2">{view.story}</p>
      <div>
        <p className="mb-1 text-[10px] font-medium tracking-wide text-ink-3 uppercase">Chocs appliqués</p>
        <ul className="flex flex-wrap gap-1.5">
          {view.shocks.map((shock) => (
            <li key={shock.channel} className="inline-flex items-center gap-1.5 rounded-full border border-line px-2 py-0.5 text-caption">
              <span className="text-ink-2">{shock.label}</span>
              <span className={cn("font-semibold tabular-nums", shock.shock < 0 ? "text-critical-text" : "text-pulse-strong")}>{signedPercent(shock.shock)}</span>
              <CalibrationBadge kind={shock.kind} short />
            </li>
          ))}
        </ul>
      </div>
      <div className="mt-auto border-t border-line pt-3">
        <p className="mb-1 text-[10px] font-medium tracking-wide text-ink-3 uppercase">{view.positive ? "Plus gros gains" : "Plus touchés"}</p>
        {top.length > 0 ? (
          <ul className="flex flex-col gap-0.5">
            {top.map((row) => (
              <li key={row.territory_id} className="flex justify-between gap-2 text-caption">
                <span className="text-ink">{row.territory_name}</span>
                <span className={cn("font-semibold tabular-nums", row.delta < 0 ? "text-critical-text" : "text-pulse-strong")}>{signedPoints(row.delta)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-caption text-ink-2">Aucun territoire touché.</p>
        )}
        <p className="mt-2 text-caption text-ink-3">
          {touched} territoire{touched > 1 ? "s" : ""} sur {view.rows.length} touché{touched > 1 ? "s" : ""} · {view.rankChanges} changement{view.rankChanges > 1 ? "s" : ""} de rang
        </p>
      </div>
    </button>
  );
}

// ---------------------------------------------------------------- conséquences détaillées

/**
 * Pourquoi un territoire perd (ou gagne) dans un scénario : scores et rangs du moteur, canal
 * principal, exposition, élasticités et variation de chaque indicateur.
 */
export function ConsequencePanel({
  stress,
  scenarioKey,
  territoryId,
  indicators,
  sheetHref,
}: {
  stress: StressTest;
  scenarioKey: string;
  territoryId: string;
  indicators: EngineIndicator[] | undefined;
  sheetHref?: string;
}) {
  const c = consequence(stress, scenarioKey, territoryId);
  if (!c) return <p className="text-small text-ink-2">Aucun résultat du moteur pour ce territoire dans ce scénario.</p>;
  const { row, scenario, main } = c;
  const tone = row.delta < 0 ? "text-critical-text" : row.delta > 0 ? "text-pulse-strong" : "text-ink-2";
  const rankText =
    c.rankShift > 0 ? `gagne ${c.rankShift} place${c.rankShift > 1 ? "s" : ""}` : c.rankShift < 0 ? `perd ${-c.rankShift} place${c.rankShift < -1 ? "s" : ""}` : "rang inchangé";
  const elasticities = main ? stress.elasticities[main.channel] ?? {} : {};
  const indicatorText = c.indicators.map((i) => `${indicatorInfo(indicators, i.key).label.replace(/\s*\(.*\)$/, "").toLowerCase()} ${signedPercent(i.change, true)}`).join(", ");

  return (
    <div key={`${scenarioKey}-${territoryId}`} className="flex animate-fade flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-caption text-ink-3">Conséquences détaillées</p>
          <h3 className="text-title font-semibold text-ink">{c.territoryName}</h3>
          <p className="text-small text-ink-2">{scenario.label}</p>
        </div>
        <span className={cn("rounded-full px-2 py-0.5 text-caption font-medium", scenario.positive ? "bg-pulse-wash text-pulse-strong" : "bg-critical-wash text-critical-text")}>
          {scenario.positive ? "Scénario favorable" : "Scénario de crise"}
        </span>
      </div>

      <dl className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        <div className="rounded-control border border-line bg-surface-2/50 p-3">
          <dt className="text-caption text-ink-3">Pulse Score</dt>
          <dd className="text-small font-semibold text-ink tabular-nums">
            {formatNumber(row.tpi_before, 1)} → {formatNumber(row.tpi_after, 1)}
          </dd>
        </div>
        <div className="rounded-control border border-line bg-surface-2/50 p-3">
          <dt className="text-caption text-ink-3">Variation</dt>
          <dd className={cn("text-small font-semibold tabular-nums", tone)}>{signedPoints(row.delta)}</dd>
        </div>
        <div className="rounded-control border border-line bg-surface-2/50 p-3">
          <dt className="text-caption text-ink-3">Rang</dt>
          <dd className="text-small font-semibold text-ink tabular-nums">
            {formatRank(row.rank_before)} → {formatRank(row.rank_after)}
          </dd>
        </div>
        <div className="rounded-control border border-line bg-surface-2/50 p-3">
          <dt className="text-caption text-ink-3">Classement</dt>
          <dd className={cn("text-small font-semibold", c.rankShift < 0 ? "text-critical-text" : c.rankShift > 0 ? "text-pulse-strong" : "text-ink")}>{rankText}</dd>
        </div>
      </dl>

      <div className="rounded-control border border-line p-3">
        <p className="mb-1 text-caption text-ink-3">Pourquoi ce résultat</p>
        {c.noEffect ? (
          <p className="text-small text-ink">
            {c.territoryName} ne varie pas dans ce scénario :{" "}
            {c.noEffect === "zero-exposure"
              ? "son exposition aux canaux choqués est nulle dans le moteur."
              : "les indicateurs que ces canaux font varier ne sont pas disponibles dans les données de ce territoire."}
          </p>
        ) : (
          <p className="text-small text-ink">
            {main ? (
              <>
                Le choc passe d'abord par le canal <strong className="font-semibold">{main.label}</strong> ({signedPercent(main.shock)} dans ce scénario), auquel {c.territoryName} est exposé à{" "}
                <strong className="font-semibold tabular-nums">{main.exposure === null ? "—" : formatNumber(main.exposure, 2)}</strong> sur 1 ({CALIBRATION_LABELS[main.kind].toLowerCase()}).{" "}
              </>
            ) : null}
            {indicatorText && <>Avec les élasticités du moteur, les indicateurs varient ainsi : {indicatorText}. </>}
            Le Pulse Score recalculé par le moteur passe de {formatNumber(row.tpi_before, 1)} à {formatNumber(row.tpi_after, 1)} ({signedPoints(row.delta)}) et le territoire {rankText === "rang inchangé" ? "garde son rang" : `${rankText} (${formatRank(row.rank_before)} → ${formatRank(row.rank_after)})`}.
          </p>
        )}
      </div>

      {c.indicators.length > 0 && (
        <div>
          <p className="mb-2 text-caption font-medium text-ink-3">Indicateurs affectés</p>
          <ul className="flex flex-col gap-2">
            {c.indicators.map((i) => {
              const info = indicatorInfo(indicators, i.key);
              const favourable = info.direction === null ? null : info.direction === "negative" ? i.change < 0 : i.change > 0;
              return (
                <li key={i.key} className="rounded-control border border-line bg-surface-2/40 p-2.5">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-small text-ink">{info.label}</span>
                    <span className={cn("text-small font-semibold tabular-nums", favourable === false ? "text-critical-text" : favourable ? "text-pulse-strong" : "text-ink")}>{signedPercent(i.change, true)}</span>
                  </div>
                  <p className="text-caption text-ink-3">
                    {favourable === null ? "Sens non déclaré par le moteur." : favourable ? "Variation favorable au score." : "Variation défavorable au score."}
                    {main && elasticities[i.key] !== undefined && ` Élasticité du canal « ${main.label} » : ${formatNumber(elasticities[i.key] ?? 0, 2)}.`}
                  </p>
                </li>
              );
            })}
          </ul>
        </div>
      )}

      <div>
        <p className="mb-2 text-caption font-medium text-ink-3">Exposition du territoire aux canaux du scénario</p>
        <ul className="flex flex-col gap-1.5">
          {c.channels.map((ch) => (
            <li key={ch.channel} className="grid grid-cols-[minmax(0,1fr)_4rem_minmax(0,6rem)_auto] items-center gap-2 text-caption">
              <span className={cn("truncate", ch.channel === main?.channel ? "font-semibold text-ink" : "text-ink-2")}>{ch.label}</span>
              <span className={cn("text-right tabular-nums", ch.shock < 0 ? "text-critical-text" : "text-pulse-strong")}>{signedPercent(ch.shock)}</span>
              <span className="h-1.5 overflow-hidden rounded-full bg-surface-3" title={`Exposition ${ch.exposure === null ? "non renseignée" : formatNumber(ch.exposure, 2)}`}>
                <span className="block h-full rounded-full bg-exp-3" style={{ width: `${(ch.exposure ?? 0) * 100}%` }} />
              </span>
              <CalibrationBadge kind={ch.kind} short />
            </li>
          ))}
        </ul>
      </div>
      {sheetHref && (
        <Link to={sheetHref} className="inline-flex items-center gap-1.5 self-start text-small font-medium text-pulse-strong hover:underline">
          Fiche du territoire <Icon name="arrow" />
        </Link>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- canaux de transmission

/** Les 6 canaux : description, calibration (mesuré / proxy / hypothèse), sources, élasticités. */
export function ChannelPanel({ stress, indicators }: { stress: StressTest; indicators: EngineIndicator[] | undefined }) {
  const { affected } = shockedIndicators(stress);
  return (
    <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
      {Object.entries(stress.channels).map(([key, channel], index) => {
        const calibration = stress.calibration[key];
        const kind = calibrationKind(calibration);
        const elasticities = Object.entries(stress.elasticities[key] ?? {});
        return (
          <article key={key} className="card animate-rise flex flex-col gap-3 p-4" style={{ animationDelay: `${index * 50}ms` }}>
            <div className="flex items-start justify-between gap-2">
              <h3 className="text-small font-semibold text-ink">{channel.label}</h3>
              <CalibrationBadge kind={kind} />
            </div>
            <p className="text-caption text-ink-2">{channel.detail}</p>
            <dl className="flex flex-col gap-1.5 text-caption">
              <div>
                <dt className="text-ink-3">Source actuelle</dt>
                <dd className="text-ink">{calibration?.source ?? "Aucune : valeur d'analyste"}</dd>
              </div>
              {calibration?.note && (
                <div>
                  <dt className="text-ink-3">Note méthodologique</dt>
                  <dd className="text-ink-2">{calibration.note}</dd>
                </div>
              )}
              <div>
                <dt className="text-ink-3">Sources pour la calibrer</dt>
                <dd className="text-ink-2">{channel.calibrate_with}</dd>
              </div>
            </dl>
            <div className="mt-auto border-t border-line pt-2">
              <p className="mb-1 text-caption text-ink-3">Élasticités du moteur (variation relative de l'indicateur par unité d'exposition × choc)</p>
              {elasticities.length === 0 ? (
                <p className="text-caption text-ink-2">Aucune élasticité déclarée.</p>
              ) : (
                <ul className="flex flex-col gap-0.5">
                  {elasticities.map(([indicator, value]) => {
                    const active = affected.includes(indicator);
                    return (
                      <li key={indicator} className={cn("flex justify-between gap-2 text-caption", active ? "text-ink" : "text-ink-3")}>
                        <span>
                          {indicatorInfo(indicators, indicator).label}
                          {!active && <span className="ml-1 italic">— absent des données, sans effet actuel</span>}
                        </span>
                        <span className="tabular-nums">{formatNumber(value, 2)}</span>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          </article>
        );
      })}
    </div>
  );
}
