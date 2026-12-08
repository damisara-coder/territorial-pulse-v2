import { Link } from "react-router";

import { useGlobalSelection } from "../../context/GlobalSelection";
import { formatRankInterval, reliabilityNotice } from "../../lib/analytics";
import { readExposure, readLever, readTypologyExplanation } from "../../lib/engine";
import { formatNumber, formatRank, formatScore } from "../../lib/format";
import { presentPriority } from "../../lib/indicatorCatalog";
import type { DashboardResponse } from "../../types/contracts";
import { AnalyticsFictiveBadge } from "../data/AnalyticsFictiveBadge";
import { PriorityBadge } from "../data/PriorityBadge";
import { TrendLabel } from "../data/TrendLabel";
import { AnimatedNumber } from "../ui/AnimatedNumber";
import { Icon } from "../ui/Icon";

/** Profil instantané du territoire en focus : score, fiabilité, lecture du moteur, priorité. */
export function FocusProfile({ row }: { row: DashboardResponse }) {
  const { withGlobals } = useGlobalSelection();
  const { analytics, rank, territory } = row;
  const id = encodeURIComponent(territory.territory_id);

  if (!analytics) {
    return <p className="text-small text-ink-2">Le module d'analyse n'a pas produit de résultat pour {territory.territory_name}.</p>;
  }

  const notice = reliabilityNotice(analytics);
  const interval = formatRankInterval(rank?.rank_interval);
  const explanation = readTypologyExplanation(analytics);
  const lever = readLever(analytics);
  const exposure = readExposure(analytics);
  const top = [...analytics.recommendations].sort((a, b) => presentPriority(a.priority).order - presentPriority(b.priority).order)[0];

  return (
    <div key={territory.territory_id} className="flex animate-fade flex-col gap-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-caption text-focus-strong">Territoire en focus</p>
          <h2 className="text-title font-semibold text-ink">{territory.territory_name}</h2>
          {analytics.typology && <p className="text-small text-ink-2">{analytics.typology}</p>}
        </div>
        <AnalyticsFictiveBadge />
      </div>

      <div className="flex items-end gap-4">
        <p className="flex items-baseline gap-1">
          <span className="text-figure font-semibold tracking-tight text-pulse-strong">
            {analytics.pulse_score === null ? "—" : <AnimatedNumber value={analytics.pulse_score} format={(n) => formatNumber(n, 1) ?? ""} />}
          </span>
          <span className="text-small text-ink-3">/ 100</span>
        </p>
        {rank && (
          <p className="pb-1.5 text-small text-ink-2">
            <span className="font-semibold text-ink">{formatRank(rank.position)}</span> sur {rank.total}
            {interval && <span className="block text-caption text-ink-3">{interval}</span>}
          </p>
        )}
      </div>

      <div className="flex flex-col gap-1.5 text-small">
        <TrendLabel trend={analytics.trend} />
        {notice && (
          <p className="font-medium text-fictive-text">
            <span aria-hidden="true">⚠ </span>
            {notice}
          </p>
        )}
      </div>

      {explanation && (
        <div className="rounded-control border border-line bg-surface-2/60 p-3 text-small">
          <p className="mb-1 text-caption font-medium text-ink-3">Forces et vigilance (module d'analyse)</p>
          <p className="text-ink">{explanation}</p>
        </div>
      )}

      <dl className="grid grid-cols-2 gap-3 text-small">
        {exposure?.resilience !== null && exposure?.resilience !== undefined && (
          <div>
            <dt className="text-caption text-ink-3">Résilience aux chocs (relative au panel)</dt>
            <dd className="font-semibold text-ink tabular-nums">{formatScore(exposure.resilience)} / 100</dd>
            {exposure.profile && <dd className="text-caption text-ink-2">{exposure.profile}</dd>}
          </div>
        )}
        {exposure?.worstLabel && (
          <div>
            <dt className="text-caption text-ink-3">Choc le plus coûteux</dt>
            <dd className="text-ink">{exposure.worstLabel}</dd>
            {exposure.worstLoss !== null && <dd className="text-caption text-ink-2 tabular-nums">{formatNumber(exposure.worstLoss, 1)} pts</dd>}
          </div>
        )}
      </dl>

      {lever && <p className="text-small text-ink-2">{lever.message}</p>}

      {top && (
        <div className="rounded-control border border-line p-3">
          <div className="mb-1.5 flex items-center justify-between gap-2">
            <p className="text-caption font-medium text-ink-3">Recommandation prioritaire</p>
            <PriorityBadge priority={top.priority} />
          </div>
          <p className="text-small font-medium text-ink">{top.title}</p>
        </div>
      )}

      <div className="flex flex-wrap gap-2 pt-1">
        <Link to={withGlobals(`/territoires/${id}`)} className="inline-flex items-center gap-1.5 rounded-control bg-pulse-700 px-3 py-1.5 text-small font-medium text-on-strong transition-colors hover:bg-pulse">
          Ouvrir la fiche <Icon name="arrow" />
        </Link>
        <Link to={withGlobals(`/decisions`)} className="inline-flex items-center gap-1.5 rounded-control border border-line-strong px-3 py-1.5 text-small text-ink transition-colors hover:bg-surface-2">
          Centre de décision
        </Link>
      </div>
    </div>
  );
}
