import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

import { ChartFrame } from "../../charts/ChartFrame";
import { RampLegend } from "../../charts/Heatmap";
import { cn } from "../../lib/cn";
import type { MapLayer } from "../../lib/mapLayers";
import { MapFallbackGrid } from "../../maps/MapFallbackGrid";
import { TerritoryMap } from "../../maps/TerritoryMap";
import type { DashboardResponse, GeoResponse, RankingItem } from "../../types/contracts";
import { LoadingState } from "../states/LoadingState";
import { Icon } from "../ui/Icon";
import { FocusProfile } from "./FocusProfile";
import { TerritorySwitcher, type SwitcherItem } from "./TerritorySwitcher";

interface TerritoryExplorerProps {
  geo: GeoResponse | undefined;
  rows: DashboardResponse[] | undefined;
  ranking: RankingItem[];
  focus: DashboardResponse | null;
  /** Territoire choisi explicitement (?t=) ; null si le focus est celui proposé par défaut. */
  selectedId: string | null;
  visibleIds: ReadonlySet<string> | null;
  onFocus: (id: string) => void;
  onOpen: (id: string) => void;
  /** Provenance des limites (attribution obligatoire). */
  attribution: ReactNode;
  csv?: Parameters<typeof ChartFrame>[0]["csv"];
  /** Couche de couleur de la carte (Pulse Score par défaut) et son sélecteur. */
  layer?: MapLayer;
  layerControls?: ReactNode;
  /** Identifiant de l'ancre (défilement du mode présentation). */
  anchorId?: string;
}

function useWindowHeight(): number {
  const [height, setHeight] = useState(() => (typeof window === "undefined" ? 800 : window.innerHeight));
  useEffect(() => {
    const onResize = () => setHeight(window.innerHeight);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  return height;
}

/**
 * Exploration territoriale : carte, panneau du territoire en focus (masquable), navigation
 * précédent / suivant et mode plein écran (API Fullscreen si disponible, sinon calque fixe).
 */
export function TerritoryExplorer({ geo, rows, ranking, focus, selectedId, visibleIds, onFocus, onOpen, attribution, csv, layer, layerControls, anchorId = "exploration" }: TerritoryExplorerProps) {
  const box = useRef<HTMLDivElement | null>(null);
  const [full, setFull] = useState(false);
  const [panelOpen, setPanelOpen] = useState(true);
  const windowHeight = useWindowHeight();
  const focusId = focus?.territory.territory_id ?? null;
  const items: SwitcherItem[] = ranking.map((r) => ({ id: r.territory_id, name: r.territory_name, position: r.position }));

  const exit = useCallback(() => {
    setFull(false);
    if (document.fullscreenElement) document.exitFullscreen().catch(() => undefined);
  }, []);
  const toggleFull = () => {
    if (full) return exit();
    setFull(true);
    box.current?.requestFullscreen?.().catch(() => undefined);
  };

  useEffect(() => {
    const onChange = () => {
      if (!document.fullscreenElement) setFull(false);
    };
    document.addEventListener("fullscreenchange", onChange);
    return () => document.removeEventListener("fullscreenchange", onChange);
  }, []);
  useEffect(() => {
    if (!full) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") exit();
    };
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = overflow;
      window.removeEventListener("keydown", onKey);
    };
  }, [full, exit]);

  const loading = geo === undefined || rows === undefined;
  // Plein écran : hauteur de la fenêtre moins l'en-tête, la légende et la note de provenance.
  const mapHeight = full ? Math.max(320, windowHeight - 250) : undefined;
  const map = loading ? (
    <LoadingState shape="block" />
  ) : geo.available ? (
    <TerritoryMap
      geo={geo}
      rows={rows}
      focusId={focusId}
      selectedId={selectedId}
      visibleIds={visibleIds}
      height={mapHeight}
      onFocus={onFocus}
      onOpen={onOpen}
      layer={layer}
      appearance={layer?.kind === "night_lights" ? "night" : "default"}
      fullscreen={{ active: full, onToggle: toggleFull }}
      panel={{ open: panelOpen, onToggle: () => setPanelOpen((open) => !open) }}
    />
  ) : (
    <MapFallbackGrid items={ranking} reason={geo.reason} focusId={focusId} onFocus={onFocus} onOpen={onOpen} />
  );

  const side = panelOpen && (
    <section
      className={cn("card flex flex-col gap-4 p-5", full ? "min-h-0 overflow-y-auto" : "animate-rise")}
      style={full ? undefined : { animationDelay: "140ms" }}
      aria-label="Territoire en focus"
    >
      {items.length > 1 && <TerritorySwitcher items={items} currentId={focusId} onSelect={onFocus} keyboard />}
      {loading ? (
        <LoadingState shape="list" />
      ) : focus ? (
        <FocusProfile row={focus} />
      ) : (
        <p className="text-small text-ink-2">Sélectionnez un territoire sur la carte.</p>
      )}
    </section>
  );

  if (full) {
    return (
      <div ref={box} className="fixed inset-0 z-50 flex flex-col gap-3 bg-paper p-3 sm:p-4" role="dialog" aria-modal="true" aria-label="Exploration de la carte en plein écran">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-title font-semibold text-ink">{layer && layer.kind !== "pulse" ? layer.title : "Exploration territoriale"}</h2>
            <p className="text-caption text-ink-3">← → : territoire précédent ou suivant · Échap : quitter le plein écran</p>
          </div>
          {layerControls}
          <button type="button" onClick={exit} className="inline-flex items-center gap-2 rounded-control border border-line-strong px-3 py-1.5 text-small text-ink transition-all hover:bg-surface-2 active:scale-[0.98]">
            <Icon name="exitFullscreen" /> Quitter le plein écran
          </button>
        </header>
        <div className={cn("grid min-h-0 flex-1 gap-3", panelOpen && "lg:grid-cols-[minmax(0,1fr)_380px]")}>
          <div className="card min-h-0 p-3">
            {map}
            <p className="mt-2 text-caption text-ink-3">
              {layer?.source && `${layer.source} `}
              {attribution}
            </p>
          </div>
          {side}
        </div>
      </div>
    );
  }

  return (
    <div ref={box} id={anchorId} className={cn("grid scroll-mt-4 items-start gap-5", panelOpen && "xl:grid-cols-[minmax(0,7fr)_minmax(0,4fr)]")}>
      <ChartFrame
        title={layer?.title ?? "Pulse Score par territoire"}
        subtitle={
          <>
            {layer?.note ? `${layer.note} ` : "Plus la teinte est claire, plus la valeur est élevée. "}
            Cliquez sur un territoire pour le mettre en focus et zoomer dessus, double-cliquez pour ouvrir sa fiche. Survolez la légende pour isoler une classe.
          </>
        }
        controls={layerControls}
        legend={!loading && !geo.available ? <RampLegend ramp="seq" domain={[0, 100]} label="Pulse Score" /> : undefined}
        footnote={
          layer?.source ? (
            <>
              {layer.source} {attribution}
            </>
          ) : (
            attribution
          )
        }
        csv={csv}
      >
        {map}
      </ChartFrame>
      {side}
    </div>
  );
}
