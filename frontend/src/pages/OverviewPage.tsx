import { useMemo } from "react";
import { useNavigate } from "react-router";

import { ChartFrame } from "../charts/ChartFrame";
import { RankingChart } from "../charts/RankingChart";
import { SourceNote } from "../components/data/SourceNote";
import { PageHeader } from "../components/layout/PageHeader";
import { AsyncContent } from "../components/states/AsyncContent";
import { useMapLayer } from "../components/stress/MapLayerPicker";
import { TerritoryExplorer } from "../components/territory/TerritoryExplorer";
import { KpiCard } from "../components/ui/KpiCard";
import { Notice } from "../components/ui/Notice";
import { useGlobalSelection } from "../context/GlobalSelection";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { usePanel } from "../hooks/usePanel";
import { formatCoverage } from "../lib/analytics";
import { filterByProfile, profileGroups } from "../lib/engine";
import { indicatorInIndex } from "../lib/mapLayers";
import { formatDate, formatNumber } from "../lib/format";
import { endpoints } from "../services/endpoints";
import type { GeoResponse } from "../types/contracts";

const one = (n: number) => formatNumber(n, 1) ?? "";

export function OverviewPage() {
  useDocumentTitle("Carte territoriale");
  const navigate = useNavigate();
  const { focusId, profile, setFocus, withGlobals } = useGlobalSelection();
  const { rows } = usePanel();
  const ranking = useApiQuery(endpoints.ranking());
  const summary = useApiQuery(endpoints.analyticsSummary());
  const geo = useApiQuery(endpoints.geoTerritories());

  const engine = summary.data?.available ? summary.data : null;
  const panel = useMemo(() => rows.data ?? [], [rows.data]);
  const profiles = useMemo(() => Object.fromEntries(panel.map((r) => [r.territory.territory_id, r.analytics?.typology ?? null])), [panel]);
  const nProfiles = profileGroups(panel).length;
  const leader = ranking.data?.items[0]?.territory_id ?? null;
  const focus = panel.find((r) => r.territory.territory_id === (focusId ?? leader)) ?? null;
  const coverages = [...new Set(panel.map((r) => r.analytics?.coverage).filter((c): c is number => typeof c === "number"))];
  const quality = engine?.engine_meta?.data_quality;
  const visibleIds = useMemo(
    () => (profile ? new Set(filterByProfile(panel, profile).map((r) => r.territory.territory_id)) : null),
    [panel, profile],
  );
  const map = useMapLayer(engine?.stress_test, panel, {}, indicatorInIndex(summary.data, "night_lights"));
  const openSheet = (id: string) => navigate(withGlobals(`/territoires/${encodeURIComponent(id)}`));
  const meta = ranking.data?.meta;

  return (
    <>
      <PageHeader
        title="Carte d'intelligence territoriale"
        lead="Où en est l'économie de chaque territoire de Tanger-Tétouan-Al Hoceïma, et où porter l'attention en priorité."
        context={[
          { label: "Période", value: meta?.period ?? "—" },
          { label: "Données du", value: formatDate(meta?.territorial_data.generated_at) ?? "—" },
          { label: "Analyses du", value: formatDate(meta?.analytics.generated_at) ?? "—" },
        ]}
      />

      <div className="flex flex-col gap-5">
        <section aria-label="Indicateurs régionaux" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard label="Pulse Score régional" value={engine?.region_summary?.regional_tpi ?? null} format={one} suffix="/ 100" hint="Calculé par le module d'analyse" />
          <KpiCard
            label="Écart entre le premier et le dernier"
            value={engine?.region_summary?.spread_top_bottom ?? null}
            format={one}
            suffix="points"
            hint={engine?.region_summary ? `${engine.region_summary.top ?? "—"} / ${engine.region_summary.bottom ?? "—"}` : undefined}
            delay={1}
          />
          <KpiCard
            label="Poids de l'indice mesuré"
            value={coverages.length === 1 && coverages[0] !== undefined ? coverages[0] * 100 : null}
            format={(n) => formatNumber(n, 0) ?? ""}
            suffix="%"
            hint={coverages.length > 1 ? `de ${formatCoverage(Math.min(...coverages))} à ${formatCoverage(Math.max(...coverages))} selon le territoire` : "Composantes réellement mesurées"}
            delay={2}
          />
          <KpiCard
            label="Contrôles qualité réussis"
            value={quality?.checks_passed ?? null}
            format={(n) => formatNumber(n, 0) ?? ""}
            suffix={quality?.checks_total ? `sur ${quality.checks_total}` : undefined}
            hint={nProfiles > 0 ? `${nProfiles} profils de territoires identifiés` : undefined}
            delay={3}
          />
        </section>

        {engine?.engine_meta?.index_notice && (
          <Notice tone="caution" title="Lecture de l'indice">
            {engine.engine_meta.index_notice}
          </Notice>
        )}

        <TerritoryExplorer
          geo={geo.data}
          rows={rows.data}
          ranking={ranking.data?.items ?? []}
          focus={focus}
          selectedId={focusId}
          visibleIds={visibleIds}
          onFocus={setFocus}
          onOpen={openSheet}
          layer={map.layer}
          layerControls={map.controls}
          attribution={geo.data?.available ? <BoundariesNote geo={geo.data} /> : "Les limites géographiques sont produites par le pipeline de données (Personne 1)."}
          csv={
            map.layer.kind === "night_lights"
              ? {
                  headers: ["Territoire", map.layer.valueLabel, "Année", "Source"],
                  rows: panel.map((r) => [
                    r.territory.territory_name,
                    r.indicators.night_lights,
                    r.indicator_years?.night_lights,
                    r.sources.night_lights,
                  ]),
                }
              : ranking.data && {
                  headers: ["Rang", "Territoire", "Pulse Score", "Rang possible min", "Rang possible max"],
                  rows: ranking.data.items.map((i) => [i.position, i.territory_name, i.pulse_score, i.rank_interval?.[0], i.rank_interval?.[1]]),
                }
          }
        />

        <ChartFrame
          title="Classement des territoires"
          subtitle={
            ranking.data?.method === "analytics_rank"
              ? "Rang calculé par le module d'analyse. La bande indique les rangs possibles quand on fait varier les poids de l'indice."
              : "Territoires triés par Pulse Score."
          }
          footnote={meta && <SourceNote meta={meta} />}
          csv={
            ranking.data && {
              headers: ["Rang", "Territoire", "Profil", "Pulse Score", "Rang possible min", "Rang possible max"],
              rows: ranking.data.items.map((i) => [i.position, i.territory_name, profiles[i.territory_id], i.pulse_score, i.rank_interval?.[0], i.rank_interval?.[1]]),
            }
          }
          delay={3}
        >
          <AsyncContent
            result={ranking}
            loadingShape="table"
            isEmpty={(data) => data.items.length === 0}
            empty={{ title: "Aucun territoire classé", message: "Aucun Pulse Score n'est disponible pour cette période." }}
          >
            {(data) => (
              <RankingChart
                items={data.items}
                profiles={profiles}
                profileFilter={profile}
                focusId={focus?.territory.territory_id ?? null}
                onFocus={setFocus}
                onOpen={openSheet}
              />
            )}
          </AsyncContent>
        </ChartFrame>
      </div>
    </>
  );
}

/** Provenance des limites affichées : source, licence, contrôles et réserve d'usage. */
function BoundariesNote({ geo }: { geo: GeoResponse }) {
  const source = geo.source ?? {};
  const towns = source.controle_villes as { villes?: number; correctes?: number } | undefined;
  const hcp = source.controle_hcp as { label_agreement?: number } | undefined;
  return (
    <>
      Limites : {source.attribution ?? source.source_amont ?? "source non déclarée"}
      {source.licence && `, licence ${source.licence}`}.{" "}
      {geo.origin === "reference" && "Limites de référence du dépôt (l'extraction geoBoundaries de la Personne 1 n'est pas présente sur ce serveur). "}
      {towns?.villes !== undefined && `Contrôle : ${towns.correctes} villes sur ${towns.villes} dans le bon territoire`}
      {hcp?.label_agreement !== undefined && `, ${formatNumber(hcp.label_agreement * 100, 0)} % d'accord avec les communes du HCP`}
      {towns?.villes !== undefined && ". "}
      {source.avertissement}
      {geo.unmatched_territory_ids.length > 0 && ` Sans limite : ${geo.unmatched_territory_ids.join(", ")}.`}
    </>
  );
}
