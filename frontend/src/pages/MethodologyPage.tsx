import { PageHeader } from "../components/layout/PageHeader";
import { AsyncContent } from "../components/states/AsyncContent";
import { Badge } from "../components/ui/Badge";
import { Panel } from "../components/ui/Panel";
import { Table, Td, Th } from "../components/ui/Table";
import { useDataStatus } from "../context/DataStatusContext";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { describeSource } from "../lib/dataNature";
import { formatDate } from "../lib/format";
import { INDICATORS } from "../lib/indicatorCatalog";
import type { HealthResponse, SourceStatus } from "../types/contracts";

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

export function MethodologyPage() {
  useDocumentTitle("Méthodologie");
  const { health, nature } = useDataStatus();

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

        <Panel title="Lire le Pulse Score">
          <div className="flex max-w-[68ch] flex-col gap-3 text-body text-ink">
            <p>
              Le Pulse Score résume plusieurs dimensions de l'économie d'un territoire sur une échelle de 0 à 100. Il est{" "}
              <strong className="font-semibold">relatif au panel</strong> : 100 désigne le territoire le mieux placé parmi
              ceux étudiés, pas une performance absolue. Ajouter ou retirer un territoire peut donc changer tous les scores.
            </p>
            <p>
              Le score, ses dimensions, la tendance et les recommandations sont calculés par le module d'analyse.
              L'interface les affiche sans les recalculer. Les pondérations sont provisoires et seront documentées par
              l'équipe d'analyse.
            </p>
          </div>
        </Panel>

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
