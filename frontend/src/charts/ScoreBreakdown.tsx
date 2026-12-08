import { MissingValue } from "../components/ui/MissingValue";
import { Table, Td, Th } from "../components/ui/Table";
import { componentRows } from "../lib/analytics";
import { formatNumber } from "../lib/format";
import { ScoreBar } from "./ScoreBar";

interface ScoreBreakdownProps {
  scores: Record<string, number | null>;
  /** Poids des composantes fournis par le moteur (méthodologie). */
  weights?: Record<string, number> | null;
  territoryName: string;
}

/**
 * Ce qui compose le Pulse Score : score de chaque composante sur 100 et son poids.
 * Une composante sans donnée est signalée « Non mesuré », jamais affichée à zéro.
 */
export function ScoreBreakdown({ scores, weights, territoryName }: ScoreBreakdownProps) {
  const rows = componentRows(scores, weights);
  return (
    <Table caption={`Score de chaque composante du Pulse Score de ${territoryName}, sur 100`}>
      <thead>
        <tr>
          <Th>Composante</Th>
          {weights && <Th numeric>Poids</Th>}
          <Th className="w-1/2">Score sur 100</Th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key}>
            <Td className="font-medium text-ink">{row.label}</Td>
            {weights && <Td numeric>{row.weight === null ? "—" : `${formatNumber(row.weight * 100, 0)} %`}</Td>}
            <Td>
              {row.score === null ? (
                <MissingValue reason="Aucune donnée mesurée pour cette composante : elle n'entre pas dans le calcul du score." />
              ) : (
                <ScoreBar value={row.score} />
              )}
            </Td>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}
