import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router";

import { ChartFrame } from "../charts/ChartFrame";
import { Heatmap, RampLegend } from "../charts/Heatmap";
import { DivergingLegend, StressMatrix } from "../charts/StressMatrix";
import { STRESS_WARNING } from "../components/stress/StressParts";
import { ScatterChart, shapePath, type ReferenceLine } from "../charts/ScatterChart";
import { PageHeader } from "../components/layout/PageHeader";
import { AsyncContent } from "../components/states/AsyncContent";
import { Notice } from "../components/ui/Notice";
import { useGlobalSelection } from "../context/GlobalSelection";
import { useApiQuery } from "../hooks/useApiQuery";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { usePanel } from "../hooks/usePanel";
import {
  PANEL_VARIABLES,
  componentMatrix,
  filterByProfile,
  getVariable,
  hypothesisShare,
  isVariableUsable,
  profileGroups,
  variableCoverage,
  type PanelVariable,
} from "../lib/engine";
import { cn } from "../lib/cn";
import { maxAbsDelta, scenarioViews } from "../lib/stress";
import { formatNumber } from "../lib/format";
import { endpoints } from "../services/endpoints";
import type { AnalyticsSummaryResponse, DashboardResponse } from "../types/contracts";

type MatrixMode = "components" | "stress";

function VariableSelect({
  id,
  label,
  value,
  onChange,
  rows,
  allowNone = false,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (key: string) => void;
  rows: DashboardResponse[];
  allowNone?: boolean;
}) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-caption font-medium text-ink-3">
        {label}
      </label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)} className="max-w-64 rounded-control border border-line bg-surface-2 px-2.5 py-1.5 text-small text-ink">
        {allowNone && <option value="">Taille fixe</option>}
        {PANEL_VARIABLES.map((variable) => {
          const usable = isVariableUsable(variable, rows);
          const n = variableCoverage(variable, rows);
          return (
            <option key={variable.key} value={variable.key} disabled={!usable}>
              {variable.label}
              {usable ? "" : ` — mesuré pour ${n}/${rows.length}`}
            </option>
          );
        })}
      </select>
    </div>
  );
}

function MatrixSection({ rows, summary, focusId, onFocus }: { rows: DashboardResponse[]; summary: AnalyticsSummaryResponse | undefined; focusId: string | null; onFocus: (id: string) => void }) {
  const navigate = useNavigate();
  const stress = summary?.stress_test ?? null;
  const hasStress = !!stress && Object.keys(stress.scenarios).length > 0;
  const [mode, setMode] = useState<MatrixMode>("components");
  const active: MatrixMode = mode === "stress" && hasStress ? "stress" : "components";
  const matrix = componentMatrix(rows, summary?.methodology?.weights);
  const views = useMemo(() => (stress ? scenarioViews(stress) : []), [stress]);
  const maxAbs = stress ? maxAbsDelta(stress) : 0;
  const share = hypothesisShare(stress);
  const territories = rows.map((r) => ({ id: r.territory.territory_id, name: r.territory.territory_name }));
  const unmeasured = matrix.columns.filter((_, i) => matrix.rows.every((r) => r.values[i] === null)).map((c) => c.label);

  return (
    <ChartFrame
      title={active === "components" ? "Ce qui compose le score de chaque territoire" : "Ce que coûterait chaque choc extérieur"}
      subtitle={
        active === "components"
          ? "Score de chaque composante du Pulse Score, sur 100. Colonnes triées par poids dans l'indice."
          : "Variation du Pulse Score (en points) si le scénario se produisait, selon le crash-test du module d'analyse : pertes en corail, gains du scénario favorable en teal. Cliquez sur une case pour l'analyse détaillée."
      }
      controls={
        <div className="flex rounded-control border border-line p-0.5" role="group" aria-label="Matrice affichée">
          {(
            [
              ["components", "Composantes du score"],
              ["stress", "Crash-test géopolitique"],
            ] as const
          ).map(([value, label]) => (
            <button
              key={value}
              type="button"
              disabled={value === "stress" && !hasStress}
              aria-pressed={active === value}
              onClick={() => setMode(value)}
              className={cn(
                "rounded-[6px] px-3 py-1 text-small transition-colors disabled:cursor-not-allowed disabled:opacity-40",
                active === value ? "bg-surface-3 text-ink" : "text-ink-2 hover:text-ink",
              )}
            >
              {label}
            </button>
          ))}
        </div>
      }
      legend={
        active === "components" ? (
          <RampLegend ramp="seq" domain={[0, 100]} label="Score sur 100" />
        ) : (
          <DivergingLegend maxAbs={maxAbs} />
        )
      }
      footnote={
        active === "components" ? (
          unmeasured.length > 0 ? `Non mesurées pour l'ensemble du panel : ${unmeasured.join(", ")}. Elles n'entrent pas dans le calcul du score.` : undefined
        ) : (
          <>
            {share && `${share.hypotheses} canaux d'exposition sur ${share.total} reposent sur des hypothèses d'analyste, pas sur des mesures. `}
            {STRESS_WARNING}{" "}
            <Link to="/crash-test" className="font-medium text-pulse-strong hover:underline">
              Ouvrir le Crash Test géopolitique
            </Link>
          </>
        )
      }
      csv={
        active === "components"
          ? { headers: ["Territoire", ...matrix.columns.map((c) => c.label)], rows: matrix.rows.map((r) => [r.territoryName, ...r.values]) }
          : {
              headers: ["Territoire", ...views.map((v) => `${v.label}${v.positive ? " (favorable)" : ""}`)],
              rows: territories.map((t) => [t.name, ...views.map((v) => v.rows.find((r) => r.territory_id === t.id)?.delta ?? null)]),
            }
      }
    >
      {active === "stress" && stress ? (
        <StressMatrix
          stress={stress}
          scenarios={views}
          territories={territories}
          maxAbs={maxAbs}
          focusId={focusId}
          onSelect={(t, s) => navigate(`/crash-test?scenario=${encodeURIComponent(s)}&t=${encodeURIComponent(t)}#consequences`)}
        />
      ) : (
      <Heatmap
        matrix={matrix}
        ramp="seq"
        domain={[0, 100]}
        format={(v) => formatNumber(v, 1) ?? ""}
        valueLabel="Score"
        focusId={focusId}
        onFocus={onFocus}
      />
      )}
    </ChartFrame>
  );
}

function ScatterSection({ rows, summary, focusId, onFocus }: { rows: DashboardResponse[]; summary: AnalyticsSummaryResponse | undefined; focusId: string | null; onFocus: (id: string) => void }) {
  const usable = PANEL_VARIABLES.filter((v) => isVariableUsable(v, rows));
  const defaultX = usable.find((v) => v.key === "score_business") ?? usable[0];
  const defaultY = usable.find((v) => v.key === "score_employment") ?? usable[1] ?? usable[0];
  const [xKey, setX] = useState(defaultX?.key ?? "");
  const [yKey, setY] = useState(defaultY?.key ?? "");
  const [sizeKey, setSize] = useState("population");
  const x = getVariable(xKey);
  const y = getVariable(yKey);
  const size = getVariable(sizeKey) ?? null;
  const groups = profileGroups(rows);
  const profileIndex = Object.fromEntries(groups.map((g, i) => [g.name, i]));
  const unique = new Set(groups.filter((g) => g.territoryIds.length === 1).map((g) => g.name));
  const regional = summary?.region_summary?.regional_tpi;
  const references: ReferenceLine[] = [];
  if (regional !== null && regional !== undefined) {
    if (xKey === "pulse_score") references.push({ axis: "x", value: regional, label: "Moyenne régionale" });
    if (yKey === "pulse_score") references.push({ axis: "y", value: regional, label: "Pulse Score régional" });
  }

  if (!x || !y || usable.length < 2) {
    return <Notice title="Analyse croisée indisponible">Moins de deux variables sont mesurées pour au moins la moitié des territoires.</Notice>;
  }

  const describe = (v: PanelVariable) => `${v.label} (${v.origin})`;
  return (
    <ChartFrame
      title="Croiser deux dimensions pour repérer les profils atypiques"
      subtitle="Chaque forme est un profil de territoire calculé par le module d'analyse ; un profil unique est nommé sur le graphique. Seules les variables mesurées pour au moins la moitié des territoires sont proposées."
      controls={
        <>
          <VariableSelect id="scatter-x" label="Axe horizontal" value={xKey} onChange={setX} rows={rows} />
          <VariableSelect id="scatter-y" label="Axe vertical" value={yKey} onChange={setY} rows={rows} />
          <VariableSelect id="scatter-size" label="Taille des bulles" value={sizeKey} onChange={setSize} rows={rows} allowNone />
        </>
      }
      legend={
        <>
          {groups.map((group) => (
            <span key={group.name} className="flex items-center gap-1.5">
              <svg width="14" height="14" viewBox="-7 -7 14 14" aria-hidden="true">
                <path d={shapePath(profileIndex[group.name] ?? 0, 60)} fill="var(--color-pulse)" />
              </svg>
              {group.name}
              {group.territoryIds.length === 1 && <span className="text-fictive-text">(profil unique)</span>}
            </span>
          ))}
          <span className="flex items-center gap-1.5">
            <span className="size-3 rounded-full bg-focus" /> territoire en focus
          </span>
        </>
      }
      footnote={`Axes : ${describe(x)} ; ${describe(y)}${size ? ` ; taille : ${describe(size)}` : ""}.`}
      csv={{
        headers: ["Territoire", "Profil", x.label, y.label, ...(size ? [size.label] : [])],
        rows: rows.map((r) => [r.territory.territory_name, r.analytics?.typology, x.read(r), y.read(r), ...(size ? [size.read(r)] : [])]),
      }}
      delay={1}
    >
      <ScatterChart rows={rows} x={x} y={y} size={size} profileIndex={profileIndex} uniqueProfiles={unique} focusId={focusId} onFocus={onFocus} references={references} />
    </ChartFrame>
  );
}

export function AnalysesPage() {
  useDocumentTitle("Explorer");
  const { focusId, profile, setFocus } = useGlobalSelection();
  const { rows } = usePanel();
  const summary = useApiQuery(endpoints.analyticsSummary());
  const filtered = useMemo(() => filterByProfile(rows.data ?? [], profile), [rows.data, profile]);

  return (
    <>
      <PageHeader
        title="Explorer le panel"
        lead="Comparer les territoires sur toutes les dimensions mesurées, et voir où le score repose sur des données ou sur des hypothèses."
        context={profile ? [{ label: "Profil filtré", value: profile }] : undefined}
      />
      <AsyncContent
        result={rows}
        loadingShape="block"
        isEmpty={(data) => data.length === 0}
        empty={{ title: "Aucun territoire disponible", message: "Le fichier de données ne contient aucun territoire." }}
      >
        {() =>
          filtered.length === 0 ? (
            <Notice title="Aucun territoire pour ce profil">Choisissez « Tous les profils » dans les filtres.</Notice>
          ) : (
            <div className="flex flex-col gap-5">
              <MatrixSection rows={filtered} summary={summary.data} focusId={focusId} onFocus={setFocus} />
              <ScatterSection rows={filtered} summary={summary.data} focusId={focusId} onFocus={setFocus} />
            </div>
          )
        }
      </AsyncContent>
    </>
  );
}
