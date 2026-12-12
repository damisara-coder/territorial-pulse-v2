import { useMemo, useState, type ReactNode } from "react";

import { exposureLayer, nightLightsLayer, pulseLayer, resilienceLayer, scenarioLayer, type LayerKind, type MapLayer } from "../../lib/mapLayers";
import type { DashboardResponse, StressTest } from "../../types/contracts";
import { Select } from "../ui/Select";

export interface LayerChoice {
  kind: LayerKind;
  scenario: string;
  channel: string;
}

/**
 * Sélecteur de couche de la carte : Pulse Score, résilience, perte dans un scénario de crise,
 * gain dans un scénario favorable, exposition à un canal (si le crash-test est disponible), et
 * luminosité nocturne (si au moins un territoire a une radiance VIIRS dans le jeu de données).
 *
 * `nightLightsInIndex` : ce que dit le moteur d'analyse de l'intégration de la radiance au
 * Pulse Score (true / false), null s'il ne dit rien.
 */
export function useMapLayer(
  stress: StressTest | null | undefined,
  rows: readonly DashboardResponse[],
  initial: Partial<LayerChoice> = {},
  nightLightsInIndex: boolean | null = null,
): { layer: MapLayer; choice: LayerChoice; setChoice: (next: Partial<LayerChoice>) => void; controls: ReactNode } {
  const adverse = useMemo(() => Object.entries(stress?.scenarios ?? {}).filter(([, s]) => !s.positive), [stress]);
  const favourable = useMemo(() => Object.entries(stress?.scenarios ?? {}).filter(([, s]) => s.positive), [stress]);
  const channels = useMemo(() => Object.entries(stress?.channels ?? {}), [stress]);
  const night = useMemo(() => nightLightsLayer(rows, nightLightsInIndex), [rows, nightLightsInIndex]);
  const [state, setState] = useState<LayerChoice>({
    kind: initial.kind ?? "pulse",
    scenario: initial.scenario ?? "",
    channel: initial.channel ?? "",
  });

  // Valeurs effectives : scénario et canal valides pour la couche choisie.
  const lossKey = adverse.some(([k]) => k === state.scenario) ? state.scenario : (adverse[0]?.[0] ?? "");
  const gainKey = favourable.some(([k]) => k === state.scenario) ? state.scenario : (favourable[0]?.[0] ?? "");
  const channelKey = channels.some(([k]) => k === state.channel) ? state.channel : (channels[0]?.[0] ?? "");
  const kind: LayerKind =
    state.kind === "night_lights"
      ? night
        ? "night_lights"
        : "pulse"
      : !stress
        ? "pulse"
        : state.kind === "gain" && favourable.length === 0
          ? "pulse"
          : state.kind;

  const layer = useMemo(() => {
    if (night && kind === "night_lights") return night;
    if (stress && kind === "resilience") return resilienceLayer(stress);
    if (stress && kind === "loss") return scenarioLayer(stress, lossKey) ?? pulseLayer(rows);
    if (stress && kind === "gain") return scenarioLayer(stress, gainKey) ?? pulseLayer(rows);
    if (stress && kind === "exposure") return exposureLayer(stress, channelKey) ?? pulseLayer(rows);
    return pulseLayer(rows);
  }, [stress, kind, lossKey, gainKey, channelKey, rows, night]);

  const kinds: { value: LayerKind; label: string }[] = [{ value: "pulse", label: "Pulse Score" }];
  if (stress) {
    kinds.push({ value: "resilience", label: "Résilience aux chocs" }, { value: "loss", label: "Perte dans un scénario de crise" });
    if (favourable.length > 0) kinds.push({ value: "gain", label: "Gain dans un scénario favorable" });
    kinds.push({ value: "exposure", label: "Exposition à un canal" });
  }
  if (night) kinds.push({ value: "night_lights", label: "Luminosité nocturne (VIIRS)" });

  const controls =
    kinds.length > 1 ? (
      <div className="flex flex-wrap items-end gap-3">
        <Select label="Couche de la carte" value={kind} onChange={(e) => setState((s) => ({ ...s, kind: e.target.value as LayerKind }))} options={kinds} />
        {kind === "loss" && (
          <Select label="Scénario de crise" value={lossKey} onChange={(e) => setState((s) => ({ ...s, scenario: e.target.value }))} options={adverse.map(([k, s]) => ({ value: k, label: s.label }))} />
        )}
        {kind === "gain" && (
          <Select label="Scénario favorable" value={gainKey} onChange={(e) => setState((s) => ({ ...s, scenario: e.target.value }))} options={favourable.map(([k, s]) => ({ value: k, label: s.label }))} />
        )}
        {kind === "exposure" && (
          <Select label="Canal d'exposition" value={channelKey} onChange={(e) => setState((s) => ({ ...s, channel: e.target.value }))} options={channels.map(([k, c]) => ({ value: k, label: c.label }))} />
        )}
      </div>
    ) : null;

  return {
    layer,
    choice: { kind, scenario: kind === "gain" ? gainKey : lossKey, channel: channelKey },
    setChoice: (next) => setState((s) => ({ ...s, ...next })),
    controls,
  };
}
