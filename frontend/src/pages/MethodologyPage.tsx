import type { ReactNode } from "react";
import { Link } from "react-router";

import { ChannelPanel, StressWarning } from "../components/stress/StressParts";
import { channelCounts, shockedIndicators } from "../lib/stress";
import { PageHeader } from "../components/layout/PageHeader";
import { AsyncContent } from "../components/states/AsyncContent";
import { Badge } from "../components/ui/Badge";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { useDataStatus } from "../context/DataStatusContext";
import { useApiQuery } from "../hooks/useApiQuery";
import { usePanel } from "../hooks/usePanel";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { formatCoverage, unavailableCapabilities } from "../lib/analytics";
import { describeSource } from "../lib/dataNature";
import { formatDate, formatNumber } from "../lib/format";
import { INDICATORS, getScoreDimension } from "../lib/indicatorCatalog";
import { endpoints } from "../services/endpoints";
import type { AnalyticsSummaryResponse, DashboardResponse, EngineIndicator, HealthResponse, SourceStatus, StressTest } from "../types/contracts";

function SourceRow({ label, producer, status }: { label: string; producer: string; status: SourceStatus }) {
  return (
    <tr>
      <Td>
        <span className="font-medium text-ink">{label}</span>
        <div className="text-caption text-ink-3">{producer}</div>
      </Td>
      <Td>
        <span className="block first-letter:uppercase">{describeSource(status)}</span>
        {status.warning && <div className="text-caption text-fictive-text">{status.warning}</div>}
        {status.error && <div className="text-caption text-critical-text">{status.error}</div>}
      </Td>
      <Td>{formatDate(status.generated_at) ?? "non déclarée"}</Td>
      <Td className="text-caption break-all text-ink-2">{status.file}</Td>
    </tr>
  );
}

function Provenance({ health }: { health: HealthResponse }) {
  return (
    <>
      <Table caption="Provenance des données affichées">
        <thead>
          <tr>
            <Th>Jeu de données</Th>
            <Th>Nature</Th>
            <Th>Produit le</Th>
            <Th>Fichier</Th>
          </tr>
        </thead>
        <tbody>
          <SourceRow label="Indicateurs territoriaux" producer="Pipeline de données (Personne 1)" status={health.territorial_data} />
          <SourceRow label="Scores et recommandations" producer="Module d'analyse (Personne 2)" status={health.analytics} />
        </tbody>
      </Table>
      {health.issues.length > 0 && (
        <div className="mt-4 rounded-control border border-fictive bg-fictive-wash p-3 text-small">
          <p className="font-medium text-fictive-text">Points d'attention signalés par le serveur</p>
          <ul className="mt-1 list-disc pl-5 text-ink">
            {health.issues.map((issue) => (
              <li key={issue}>{issue}</li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}

function EngineMethod({ summary }: { summary: AnalyticsSummaryResponse }) {
  const method = summary.methodology;
  const meta = summary.engine_meta;
  if (!method) return null;
  const weights = Object.entries(method.weights).sort(([, a], [, b]) => b - a);
  return (
    <div className="flex flex-col gap-5">
      <p className="text-body text-ink">
        Formule : <span className="font-medium">{method.formula}</span>
      </p>
      <Table caption="Poids des composantes du Pulse Score">
        <thead>
          <tr>
            <Th>Composante</Th>
            <Th numeric>Poids</Th>
            <Th>Données disponibles</Th>
          </tr>
        </thead>
        <tbody>
          {weights.map(([key, weight]) => {
            const indicators = method.indicators.filter((indicator) => indicator.component === key);
            const present = indicators.filter(
              (indicator) =>
                !(meta?.missing_indicators ?? []).includes(indicator.key) &&
                !(indicator.key in (meta?.excluded_indicators ?? {})),
            );
            return (
              <tr key={key}>
                <Td className="font-medium text-ink">{getScoreDimension(key).label}</Td>
                <Td numeric>{formatNumber(weight * 100, 0)}&nbsp;%</Td>
                <Td className="text-ink-2">
                  {present.length > 0 ? present.map((indicator) => indicator.label).join(", ") : "Aucune : composante non mesurée"}
                </Td>
              </tr>
            );
          })}
        </tbody>
      </Table>
      <div className="flex max-w-[80ch] flex-col gap-2 text-small text-ink-2">
        <p>
          <span className="font-medium text-ink">Normalisation. </span>
          {method.normalisation}
        </p>
        <p>
          <span className="font-medium text-ink">Valeurs manquantes. </span>
          {method.missing_values}
        </p>
      </div>
    </div>
  );
}

function EngineLimits({ summary }: { summary: AnalyticsSummaryResponse }) {
  const meta = summary.engine_meta;
  if (!meta) return null;
  const unavailable = unavailableCapabilities(meta.capabilities);
  const excluded = Object.entries(meta.excluded_indicators ?? {});
  const engineLabel = (key: string) => summary.methodology?.indicators.find((i) => i.key === key)?.label ?? key;
  const quality = meta.data_quality;
  return (
    <div className="flex max-w-[80ch] flex-col gap-4 text-small">
      <p className="text-ink">
        Données analysées : <span className="font-medium">{meta.data_mode ?? "non précisé"}</span>, période{" "}
        <span className="font-medium">{meta.latest_period ?? "non précisée"}</span>. Résultats produits le{" "}
        {formatDate(meta.generated_at) ?? "date non déclarée"}.
      </p>
      {meta.index_notice && <p className="text-ink">{meta.index_notice}</p>}
      {quality && (
        <p className="text-ink">
          Complétude des données : <span className="font-medium">{formatCoverage(quality.completeness_rate) ?? "non précisée"}</span>
          {quality.checks_total ? (
            <>
              {" "}; contrôles qualité réussis : <span className="font-medium">{quality.checks_passed} sur {quality.checks_total}</span>
            </>
          ) : null}
          .
        </p>
      )}
      {excluded.length > 0 && (
        <div>
          <p className="font-medium text-ink">Indicateurs écartés de l'indice</p>
          <ul className="mt-1 list-disc pl-5 text-ink-2">
            {excluded.map(([key, reason]) => (
              <li key={key}>
                <span className="font-medium text-ink">{engineLabel(key)}</span> : {reason}
              </li>
            ))}
          </ul>
        </div>
      )}
      {unavailable.length > 0 && (
        <div>
          <p className="font-medium text-ink">Analyses impossibles avec les données actuelles</p>
          <p className="mt-1 text-ink-2">{unavailable.join(", ")}.</p>
          {meta.nowcast_unavailable_reason && <p className="mt-1 text-ink-2">{meta.nowcast_unavailable_reason}</p>}
        </div>
      )}
    </div>
  );
}

/** Pourquoi un indicateur prévu par la méthode n'a pas de donnée pour l'instant. */
const PENDING_REASON: Record<string, string> = {
  night_lights:
    "Le composite satellite VIIRS exige un compte gratuit (Earth Observation Group). La chaîne de calcul par province est déjà écrite et testée : il reste à télécharger le fichier.",
  search_interest:
    "Google Trends ne publie pas d'indice par province, au mieux par région : non collecté pour cette version.",
  job_offers: "Aucune source publique agrégée par province n'a pu être collectée dans le délai du datathon.",
  business_creations:
    "Les créations d'entreprises (OMPIC) ne sont pas publiées par province : le stock d'établissements (HCP, 2024) est utilisé à la place.",
};

function IndicatorRow({ indicator, note }: { indicator: EngineIndicator; note?: ReactNode }) {
  return (
    <li className="flex flex-col gap-1 py-4 first:pt-0 last:pb-0">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-semibold text-ink">{indicator.label}</span>
        <Badge>{indicator.kind === "alternative" ? "Source alternative" : "Source officielle"}</Badge>
        <span className="text-small text-ink-3">{getScoreDimension(indicator.component).label}</span>
      </div>
      <p className="max-w-[80ch] text-small text-ink">{indicator.interpretation}</p>
      <p className="max-w-[80ch] text-small text-ink-2">
        <span className="text-ink-3">Limites : </span>
        {indicator.limits}
      </p>
      {note}
    </li>
  );
}

/**
 * Indicateur que le moteur déclare manquant mais que le jeu de données contient déjà (collecte
 * postérieure aux résultats d'analyse) : on le dit, avec sa source et sa couverture réelles.
 */
function collectedStatus(rows: readonly DashboardResponse[], key: string): string | null {
  const filled = rows.filter((r) => typeof r.indicators[key] === "number");
  if (filled.length === 0) return null;
  const sources = [...new Set(filled.map((r) => r.sources[key]).filter((v): v is string => typeof v === "string" && v !== ""))];
  const years = [...new Set(filled.map((r) => r.indicator_years?.[key]).filter((v): v is number => typeof v === "number"))].sort();
  const detail = [sources.join(", "), years.join(", "), `${filled.length} territoires sur ${rows.length}`].filter(Boolean).join(", ");
  return `collecté dans le jeu de données (${detail})${key === "night_lights" ? " et visible sur la carte, couche « Luminosité nocturne »" : ""}, mais pas encore intégré à l'indice par le module d'analyse.`;
}

function EngineIndicators({ summary }: { summary: AnalyticsSummaryResponse }) {
  const { rows } = usePanel();
  const panel = rows.data ?? [];
  const indicators = summary.methodology?.indicators ?? [];
  if (indicators.length === 0) return null;
  const missing = summary.engine_meta?.missing_indicators ?? [];
  const excluded = summary.engine_meta?.excluded_indicators ?? {};
  const used = indicators.filter((i) => !missing.includes(i.key) && !(i.key in excluded));
  const pending = indicators.filter((i) => missing.includes(i.key) || i.key in excluded);
  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="mb-3 flex flex-wrap items-center gap-2 font-medium text-ink">
          Utilisés dans l'indice <Badge tone="good">{used.length} indicateurs mesurés</Badge>
        </p>
        <ul className="flex flex-col divide-y divide-line">
          {used.map((indicator) => (
            <IndicatorRow key={indicator.key} indicator={indicator} />
          ))}
        </ul>
      </div>
      {pending.length > 0 && (
        <div>
          <p className="flex flex-wrap items-center gap-2 font-medium text-ink">
            Prévus par la méthode, en attente de données <Badge>{pending.length} indicateurs</Badge>
          </p>
          <p className="mt-1 mb-3 max-w-[80ch] text-small text-ink-2">
            Le moteur est prêt à les intégrer : il suffit de les ajouter au jeu de données. En attendant, ils ne
            sont ni estimés ni remplacés par zéro, et l'indice est calculé sur les composantes mesurées.
          </p>
          <ul className="flex flex-col divide-y divide-line">
            {pending.map((indicator) => (
              <IndicatorRow
                key={indicator.key}
                indicator={indicator}
                note={
                  <p className="max-w-[80ch] text-small text-ink-2">
                    <span className="text-ink-3">Statut : </span>
                    {indicator.key in excluded
                      ? `mesuré pour trop peu de territoires, écarté de l'indice (${(excluded[indicator.key] ?? "").replace(/\.$/, "")})`
                      : (collectedStatus(panel, indicator.key) ?? PENDING_REASON[indicator.key] ?? "non collecté pour cette version.")}
                  </p>
                }
              />
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

/** Décompte mesuré / proxy / hypothèse et indicateurs réellement touchés par les chocs. */
function StressCalibrationSummary({ stress }: { stress: StressTest }) {
  const counts = channelCounts(stress);
  const { affected, inert } = shockedIndicators(stress);
  return (
    <ul className="flex flex-col gap-1 text-small text-ink-2">
      <li>
        Canaux : {counts.measured} mesuré{counts.measured > 1 ? "s" : ""}, {counts.proxy} proxy mesuré{counts.proxy > 1 ? "s" : ""}, {counts.hypothesis} hypothèse{counts.hypothesis > 1 ? "s" : ""} d'analyste
        {counts.unknown > 0 ? `, ${counts.unknown} sans statut` : ""} (sur {counts.total}).
      </li>
      <li>Indicateurs effectivement touchés par les chocs avec les données actuelles : {affected.join(", ") || "aucun"}.</li>
      {inert.length > 0 && <li>Prévus par les élasticités mais absents des données (sans effet) : {inert.join(", ")}.</li>}
      <li>Les scores étant bornés entre 0 et 100, un indicateur déjà au plancher ne peut plus baisser : la perte d'un territoire fragile peut être sous-estimée.</li>
      <li>La résilience (0–100) est relative au panel des 8 territoires ; ce n'est pas une probabilité de résister à un choc.</li>
    </ul>
  );
}

export function MethodologyPage() {
  useDocumentTitle("Méthodologie");
  const { health, nature } = useDataStatus();
  const summary = useApiQuery(endpoints.analyticsSummary());
  const engine = summary.data?.available ? summary.data : null;

  return (
    <>
      <PageHeader
        title="Méthodologie et sources"
        lead="D'où viennent les chiffres affichés, comment lire le Pulse Score, et les limites de chaque indicateur."
      />
      <div className="flex flex-col gap-6">
        <Panel title="Provenance des données" description={nature?.description}>
          <AsyncContent result={health} loadingShape="table">
            {(data) => <Provenance health={data} />}
          </AsyncContent>
        </Panel>

        {engine && (
          <>
            <Panel
              title="Méthode de calcul du Pulse Score"
              description="Méthode appliquée par le module d'analyse, telle qu'il la décrit dans ses résultats."
            >
              <EngineMethod summary={engine} />
            </Panel>
            <Panel title="Ce que les données permettent aujourd'hui">
              <EngineLimits summary={engine} />
            </Panel>
          </>
        )}

        {engine?.stress_test && (
          <Panel
            title="Crash-test géopolitique : méthode et calibration"
            description="Comment le module d'analyse simule les chocs extérieurs, et ce qui est mesuré, approché par un proxy ou posé par hypothèse."
            footnote={
              <Link to="/crash-test" className="font-medium text-pulse-strong hover:underline">
                Résultats complets dans le Crash Test géopolitique
              </Link>
            }
          >
            <div className="flex flex-col gap-4">
              <StressWarning />
              <p className="max-w-[90ch] text-small text-ink">{engine.stress_test.method}</p>
              <StressCalibrationSummary stress={engine.stress_test} />
              <ChannelPanel stress={engine.stress_test} indicators={engine.methodology?.indicators} />
            </div>
          </Panel>
        )}

        <Panel title="Lire le Pulse Score">
          <div className="flex max-w-[68ch] flex-col gap-3 text-body text-ink">
            <p>
              Le Pulse Score résume plusieurs dimensions de l'économie d'un territoire sur une échelle de 0 à 100. Il est{" "}
              <strong className="font-semibold">relatif au panel</strong> : 100 désigne le territoire le mieux placé parmi
              ceux étudiés, pas une performance absolue. Ajouter ou retirer un territoire peut donc changer tous les scores.
            </p>
            <p>
              Le score, ses dimensions, la tendance et les recommandations sont calculés par le module d'analyse.
              L'interface les affiche sans les recalculer. Les pondérations sont des choix de modélisation : le
              « rang possible » indique comment le classement varie quand on les modifie.
            </p>
          </div>
        </Panel>

        {engine && (
          <Panel
            title="Indicateurs du module d'analyse"
            description="Ce que mesure chaque indicateur, ses limites, et s'il est déjà alimenté par des données réelles."
          >
            <EngineIndicators summary={engine} />
          </Panel>
        )}

        <Panel
          title="Indicateurs et précautions de lecture"
          footnote="Définitions reprises du contrat de données (docs/api_contract.md, version 0.3.0)."
        >
          <ul className="flex flex-col divide-y divide-line">
            {INDICATORS.map((indicator) => (
              <li key={indicator.key} className="flex flex-col gap-1 py-4 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-ink">{indicator.label}</span>
                  {indicator.isAlternative && <Badge>Source alternative</Badge>}
                  {indicator.unit && <span className="text-small text-ink-3">en {indicator.unit}</span>}
                  {indicator.kind === "percent" && <span className="text-small text-ink-3">en %</span>}
                </div>
                {indicator.caveat && <p className="max-w-[80ch] text-small text-ink-2">{indicator.caveat}</p>}
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
}
