import { useMemo, type ReactNode } from "react";
import { useNavigate } from "react-router";

import { ChartFrame } from "../charts/ChartFrame";
import { PageHeader } from "../components/layout/PageHeader";
import { EmptyState } from "../components/states/EmptyState";
import { LoadingState } from "../components/states/LoadingState";
import { KpiCard } from "../components/ui/KpiCard";
import { Notice } from "../components/ui/Notice";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { useGlobalSelection } from "../context/GlobalSelection";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { usePanel } from "../hooks/usePanel";
import { cn } from "../lib/cn";
import { formatDate, formatNumber, formatRank, formatScore } from "../lib/format";
import { getIndicator } from "../lib/indicatorCatalog";
import { indicatorInIndex, layerStep, nightLightsLayer, type MapLayer } from "../lib/mapLayers";
import { NIGHT_LIGHTS_KEY, NIGHT_LIGHTS_SOURCES, nightLightsSummary, type NightLightsEntry, type NightLightsSummary } from "../lib/nightLights";
import { TerritoryMap } from "../maps/TerritoryMap";
import { endpoints } from "../services/endpoints";
import type { DashboardResponse, GeoResponse } from "../types/contracts";

/** Couleur et éclat d'une classe de radiance (0–4), alignés sur les points lumineux de la carte. */
const lightStyle = (step: number) => ({ backgroundColor: "var(--color-citylight)", opacity: 0.3 + 0.175 * step });

/** Radiance avec 2 décimales sous 1, 1 au-delà (même règle que la carte). */
const radiance = (v: number | null): string => (v === null ? "—" : (formatNumber(v, v < 1 ? 2 : 1) ?? "—"));
const UNIT = getIndicator(NIGHT_LIGHTS_KEY).unit;

/**
 * Luminosité nocturne : état de la radiance VIIRS des 8 provinces, carte en rendu nuit,
 * classement, détail de la province sélectionnée et précautions de lecture. Valeurs brutes du
 * jeu de données de la Personne 1 ; Pulse Score et rangs affichés tels que le module d'analyse
 * les fournit.
 */
export function NightLightsPage() {
  useDocumentTitle("Luminosité nocturne");
  const { rows } = usePanel();
  const summary = useApiQuery(endpoints.analyticsSummary());
  const geo = useApiQuery(endpoints.geoTerritories());
  const panel = useMemo(() => rows.data ?? [], [rows.data]);
  const inIndex = indicatorInIndex(summary.data, NIGHT_LIGHTS_KEY);
  // L'intégration au Pulse Score est signalée par l'encadré de la page, pas répétée dans la note de la carte.
  const layer = useMemo(() => nightLightsLayer(panel, null), [panel]);
  const synthesis = useMemo(() => nightLightsSummary(panel), [panel]);

  return (
    <>
      <PageHeader
        title="Luminosité nocturne"
        lead="Où la lumière artificielle se concentre la nuit dans les provinces de Tanger-Tétouan-Al Hoceïma : un signal satellite de l'urbanisation et de l'activité, à lire en relatif."
        context={[
          { label: "Année de la mesure", value: synthesis.years.length > 0 ? synthesis.years.join(", ") : "—" },
          { label: "Source", value: synthesis.sources.length > 0 ? synthesis.sources.join(", ") : "—" },
          { label: "Données du", value: formatDate(rows.data?.[0]?.meta.territorial_data.generated_at) ?? "—" },
        ]}
      />
      {rows.status === "loading" || rows.status === "idle" ? (
        <LoadingState shape="tiles" />
      ) : rows.status === "error" ? (
        <EmptyState title="Données des territoires indisponibles" message="L'API n'a pas pu fournir les indicateurs des territoires. Réessayez plus tard." />
      ) : !layer ? (
        <EmptyState
          title="Aucune radiance nocturne dans le jeu de données"
          message="Aucun territoire n'a de valeur pour l'indicateur night_lights sur ce serveur : rien n'est affiché, aucune valeur n'est estimée. Elle apparaîtra dès que le pipeline de données l'aura intégrée."
        />
      ) : (
        <NightLightsContent rows={panel} layer={layer} synthesis={synthesis} geo={geo.data ?? null} geoLoading={geo.status === "loading" || geo.status === "idle"} inIndex={inIndex} />
      )}
    </>
  );
}

function NightLightsContent({
  rows,
  layer,
  synthesis,
  geo,
  geoLoading,
  inIndex,
}: {
  rows: DashboardResponse[];
  layer: MapLayer;
  synthesis: NightLightsSummary;
  geo: GeoResponse | null;
  geoLoading: boolean;
  inIndex: boolean | null;
}) {
  const navigate = useNavigate();
  const { focusId, setFocus, withGlobals } = useGlobalSelection();
  const { brightest, dimmest, ratio } = synthesis;
  const focus = synthesis.entries.find((e) => e.territoryId === focusId) ?? brightest;
  const openSheet = (id: string) => navigate(withGlobals(`/territoires/${encodeURIComponent(id)}`));
  const message =
    brightest && dimmest && ratio !== null
      ? `${brightest.name} est la province la plus lumineuse, environ ${formatNumber(ratio, 0)} fois plus que ${dimmest.name}`
      : "Radiance nocturne moyenne par province";
  const source = synthesis.sources.map((id) => NIGHT_LIGHTS_SOURCES[id]).find(Boolean);

  return (
    <div className="flex flex-col gap-5">
      <section aria-label="Repères de luminosité" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Province la plus lumineuse" value={brightest?.value ?? null} format={radiance} suffix={UNIT} hint={brightest?.name} />
        <KpiCard label="Province la moins lumineuse" value={dimmest?.value ?? null} format={radiance} suffix={UNIT} hint={dimmest?.name} delay={1} />
        <KpiCard
          label="Écart entre les extrêmes"
          value={ratio}
          format={(n) => `× ${formatNumber(n, 0) ?? ""}`}
          hint="Radiance la plus forte divisée par la plus faible"
          delay={2}
        />
        <KpiCard
          label="Provinces mesurées"
          value={synthesis.measured}
          format={(n) => formatNumber(n, 0) ?? ""}
          suffix={`sur ${synthesis.total}`}
          hint={synthesis.years.length > 0 ? `Mesure satellite de ${synthesis.years.join(", ")}` : undefined}
          delay={3}
        />
      </section>

      {inIndex === false && (
        <Notice title="Pas encore dans le Pulse Score">
          La radiance est dans le jeu de données, mais le module d'analyse ne l'a pas encore intégrée à l'indice : les scores et les rangs
          affichés ici n'en tiennent pas compte. Ils le feront quand le moteur sera relancé sur ce jeu de données.
        </Notice>
      )}

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,7fr)_minmax(0,4fr)]">
        <ChartFrame
          title={message}
          subtitle={`${layer.note ?? ""} Plus les points d'une province sont nombreux et brillants, plus sa radiance moyenne est forte. Cliquez pour la sélectionner, double-cliquez pour ouvrir sa fiche.`}
          footnote={
            <>
              {layer.source} {geo?.available && geo.source?.attribution ? `Limites : ${geo.source.attribution}${geo.source.licence ? `, licence ${geo.source.licence}` : ""}.` : null}
            </>
          }
          csv={{
            headers: ["Rang de luminosité", "Territoire", `Radiance moyenne (${UNIT})`, "Année", "Source"],
            rows: synthesis.entries.map((e) => [e.lightRank, e.name, e.value, e.year, e.source]),
          }}
        >
          {geoLoading ? (
            <LoadingState label="Chargement des limites…" />
          ) : !geo?.available ? (
            <EmptyState title="Limites géographiques indisponibles" message="Le classement et le tableau ci-dessous restent disponibles." />
          ) : (
            <TerritoryMap geo={geo} rows={rows} focusId={focus?.territoryId ?? null} selectedId={focusId} onFocus={setFocus} onOpen={openSheet} layer={layer} appearance="night" />
          )}
        </ChartFrame>

        <div className="flex flex-col gap-5">
          {focus && <FocusCard entry={focus} total={synthesis.measured} layer={layer} onOpen={openSheet} />}
          <Panel title="Classement par radiance" description="Radiance moyenne de chaque province, de la plus lumineuse à la plus sombre." delay={1}>
            <ol className="flex flex-col gap-1 px-3 pb-4">
              {synthesis.entries.map((entry) => (
                <RadianceBar
                  key={entry.territoryId}
                  entry={entry}
                  max={brightest?.value ?? 1}
                  layer={layer}
                  active={entry.territoryId === focus?.territoryId}
                  onSelect={() => setFocus(entry.territoryId)}
                />
              ))}
            </ol>
          </Panel>
        </div>
      </div>

      <Panel
        title="Lumière et Pulse Score, province par province"
        description="Rang de luminosité à côté du rang Pulse Score calculé par le module d'analyse : deux lectures différentes, à ne pas confondre."
        delay={2}
      >
        <div className="px-5 pb-5">
          <Table caption="Radiance nocturne, Pulse Score et population de chaque province">
            <thead>
              <tr>
                <Th numeric>Rang lumière</Th>
                <Th>Province</Th>
                <Th numeric>Radiance ({UNIT})</Th>
                <Th numeric>Pulse Score</Th>
                <Th numeric>Rang Pulse Score</Th>
                <Th numeric>Population</Th>
              </tr>
            </thead>
            <tbody>
              {synthesis.entries.map((e) => (
                <tr key={e.territoryId} className={cn(e.territoryId === focus?.territoryId && "bg-surface-2")}>
                  <Td numeric>{e.lightRank === null ? "—" : formatRank(e.lightRank)}</Td>
                  <Td>
                    <button type="button" onClick={() => setFocus(e.territoryId)} className="text-left font-medium text-ink hover:text-pulse-strong">
                      {e.name}
                    </button>
                  </Td>
                  <Td numeric>{e.value === null ? "non mesuré" : radiance(e.value)}</Td>
                  <Td numeric>{formatScore(e.pulseScore) ?? "—"}</Td>
                  <Td numeric>{e.pulseRank === null ? "—" : formatRank(e.pulseRank)}</Td>
                  <Td numeric>{formatNumber(e.population, 0) ?? "—"}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        </div>
      </Panel>

      <Panel title="Comment lire ce signal" delay={3}>
        <div className="grid gap-5 px-5 pb-5 md:grid-cols-3">
          <Reading title="Une densité, pas un volume">
            La valeur est la radiance moyenne des pixels de la province. Une petite préfecture très urbanisée peut égaler une grande province
            qui compte pourtant plus d'habitants et d'activité au total.
          </Reading>
          <Reading title="Un signal indirect">{getIndicator(NIGHT_LIGHTS_KEY).caveat}</Reading>
          <Reading title="D'où vient la mesure">
            {source ? `${source.product}. ${source.detail}` : "Source déclarée par le jeu de données."}{" "}
            {synthesis.sources.length > 0 && `Identifiant : ${synthesis.sources.join(", ")}.`}
          </Reading>
        </div>
      </Panel>
    </div>
  );
}

function FocusCard({ entry, total, layer, onOpen }: { entry: NightLightsEntry; total: number; layer: MapLayer; onOpen: (id: string) => void }) {
  const step = layerStep(layer, entry.value);
  return (
    <section aria-live="polite" className="card animate-rise flex flex-col gap-3 p-5">
      <div>
        <p className="text-caption text-ink-3">Province sélectionnée</p>
        <h2 className="text-title font-semibold text-ink">{entry.name}</h2>
      </div>
      {entry.value === null ? (
        <p className="text-small text-ink-2">Radiance non mesurée pour cette province : aucune valeur n'est estimée.</p>
      ) : (
        <>
          <p className="flex items-baseline gap-2">
            {typeof step === "number" && (
              <span aria-hidden="true" className="size-3 self-center rounded-full" style={{ ...lightStyle(step), boxShadow: "0 0 12px var(--color-citylight-glow)" }} />
            )}
            <span className="text-display font-semibold tracking-tight text-ink tabular-nums">{radiance(entry.value)}</span>
            <span className="text-small text-ink-3">{UNIT}</span>
          </p>
          <dl className="grid grid-cols-2 gap-3 text-small">
            <div>
              <dt className="text-ink-3">Luminosité</dt>
              <dd className="font-medium text-ink">
                {entry.lightRank === null ? "—" : `${formatRank(entry.lightRank)} sur ${total}`}
              </dd>
            </div>
            <div>
              <dt className="text-ink-3">Pulse Score (module d'analyse)</dt>
              <dd className="font-medium text-ink">
                {formatScore(entry.pulseScore) ?? "—"}
                {entry.pulseRank !== null && <span className="text-ink-2"> · {formatRank(entry.pulseRank)}</span>}
              </dd>
            </div>
            <div>
              <dt className="text-ink-3">Année de la mesure</dt>
              <dd className="font-medium text-ink">{entry.year ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-ink-3">Source</dt>
              <dd className="font-medium text-ink">{entry.source ?? "—"}</dd>
            </div>
          </dl>
        </>
      )}
      <button type="button" onClick={() => onOpen(entry.territoryId)} className="self-start text-small font-medium text-pulse-strong hover:underline">
        Ouvrir la fiche de {entry.name}
      </button>
    </section>
  );
}

function RadianceBar({ entry, max, layer, active, onSelect }: { entry: NightLightsEntry; max: number; layer: MapLayer; active: boolean; onSelect: () => void }) {
  const step = layerStep(layer, entry.value);
  const width = entry.value === null || max <= 0 ? 0 : Math.max(2, (entry.value / max) * 100);
  return (
    <li>
      <button
        type="button"
        onClick={onSelect}
        aria-pressed={active}
        aria-label={`${entry.name} : ${entry.value === null ? "radiance non mesurée" : `${radiance(entry.value)} ${UNIT}`}`}
        className={cn("grid w-full grid-cols-[7.5rem_minmax(0,1fr)_3rem] items-center gap-3 rounded-control px-2 py-1.5 text-left transition-colors", active ? "bg-surface-3" : "hover:bg-surface-2")}
      >
        <span className={cn("truncate text-small", active ? "font-semibold text-ink" : "text-ink-2")}>{entry.name}</span>
        <span className="h-2.5 overflow-hidden rounded-full bg-surface-3">
          {entry.value === null ? (
            <span className="bg-hatch-missing block h-full w-full" />
          ) : (
            <span
              className="bar-grow block h-full rounded-full"
              style={{ width: `${width}%`, ...(typeof step === "number" ? lightStyle(step) : {}), boxShadow: typeof step === "number" && step >= 3 ? "0 0 10px var(--color-citylight-glow)" : undefined }}
            />
          )}
        </span>
        <span className={cn("text-right text-small font-medium tabular-nums", entry.value === null ? "text-ink-3" : "text-ink")}>
          {radiance(entry.value)}
        </span>
      </button>
    </li>
  );
}

function Reading({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <p className="font-medium text-ink">{title}</p>
      <p className="max-w-[60ch] text-small text-ink-2">{children}</p>
    </div>
  );
}
