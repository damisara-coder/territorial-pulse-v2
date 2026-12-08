/**
 * Lectures d'affichage des résultats du moteur : ordre de navigation, composantes extrêmes,
 * écarts entre territoires comparés, parcours de présentation.
 *
 * Aucun score n'est recalculé : on trie, on compare et on soustrait des valeurs fournies par le
 * moteur (Personne 2). Une composante non mesurée (null) n'est jamais traitée comme 0 : elle est
 * exclue des comparaisons et signalée comme telle.
 */

import { componentRows } from "./analytics";
import { vulnerabilityExtremes } from "./stress";
import type { AnalyticsResult, AnalyticsSummaryResponse, RankingItem, Recommendation } from "../types/contracts";

// ---------------------------------------------------------------- navigation

/** Précédent / suivant dans l'ordre donné (classement), en boucle. */
export function neighbors(order: readonly string[], id: string): { prev: string | null; next: string | null; index: number } {
  const index = order.indexOf(id);
  if (index < 0 || order.length < 2) return { prev: null, next: null, index };
  return {
    prev: order[(index - 1 + order.length) % order.length] ?? null,
    next: order[(index + 1) % order.length] ?? null,
    index,
  };
}

// ---------------------------------------------------------------- composantes

export interface ComponentReading {
  key: string;
  label: string;
  score: number;
  weight: number | null;
}

/** Composantes mesurées triées de la plus haute à la plus basse (scores du moteur). */
export function measuredComponents(
  scores: Record<string, number | null> | null | undefined,
  weights: Record<string, number> | null | undefined,
): ComponentReading[] {
  return componentRows(scores ?? {}, weights)
    .filter((row): row is typeof row & { score: number } => typeof row.score === "number")
    .map((row) => ({ key: row.key, label: row.label, score: row.score, weight: row.weight }))
    .sort((a, b) => b.score - a.score);
}

/** Composante mesurée la plus haute et la plus basse ; null s'il y en a moins de deux. */
export function componentExtremes(
  scores: Record<string, number | null> | null | undefined,
  weights: Record<string, number> | null | undefined,
): { strongest: ComponentReading; weakest: ComponentReading } | null {
  const measured = measuredComponents(scores, weights);
  const strongest = measured[0];
  const weakest = measured[measured.length - 1];
  return measured.length >= 2 && strongest && weakest ? { strongest, weakest } : null;
}

/** Recommandations triées par priorité (haute, moyenne, basse, puis autres). */
export function byPriority(recommendations: readonly Recommendation[]): Recommendation[] {
  const order: Record<string, number> = { high: 0, medium: 1, low: 2 };
  return [...recommendations].sort((a, b) => (order[a.priority ?? ""] ?? 3) - (order[b.priority ?? ""] ?? 3));
}

// ---------------------------------------------------------------- comparaison

export interface CompareSubject {
  id: string;
  name: string;
  analytics: AnalyticsResult | null;
}

export interface ComponentGap {
  key: string;
  label: string;
  /** Écart entre la valeur la plus haute et la plus basse parmi les territoires mesurés. */
  gap: number;
  leader: string;
  laggard: string;
  values: (number | null)[];
}

export interface CompareInsights {
  /** Écart de Pulse Score entre le premier et le dernier des territoires comparés. */
  scoreGap: { gap: number; leader: string; laggard: string } | null;
  /** Les intervalles de rang se recouvrent : l'ordre dépend des poids choisis. */
  ranksOverlap: boolean;
  /** Composantes mesurées pour tous les territoires, de l'écart le plus fort au plus faible. */
  componentGaps: ComponentGap[];
  /** Composantes non mesurées pour au moins un territoire (jamais comparées). */
  notComparable: string[];
}

export function compareInsights(subjects: readonly CompareSubject[], weights: Record<string, number> | null | undefined): CompareInsights {
  const scored = subjects.filter((s) => typeof s.analytics?.pulse_score === "number");
  const sorted = [...scored].sort((a, b) => (b.analytics?.pulse_score ?? 0) - (a.analytics?.pulse_score ?? 0));
  const top = sorted[0];
  const bottom = sorted[sorted.length - 1];
  const scoreGap =
    sorted.length >= 2 && top && bottom
      ? { gap: (top.analytics?.pulse_score ?? 0) - (bottom.analytics?.pulse_score ?? 0), leader: top.name, laggard: bottom.name }
      : null;

  const intervals = subjects.map((s) => s.analytics?.rank_interval).filter((i): i is number[] => Array.isArray(i) && i.length === 2);
  let ranksOverlap = false;
  for (let i = 0; i < intervals.length; i++) {
    for (let j = i + 1; j < intervals.length; j++) {
      const [a0 = 0, a1 = 0] = intervals[i] ?? [];
      const [b0 = 0, b1 = 0] = intervals[j] ?? [];
      if (a0 <= b1 && b0 <= a1) ranksOverlap = true;
    }
  }

  const rows = componentRows(subjects[0]?.analytics?.scores ?? {}, weights);
  const componentGaps: ComponentGap[] = [];
  const notComparable: string[] = [];
  for (const row of rows) {
    const values = subjects.map((s) => {
      const v = s.analytics?.scores[row.key];
      return typeof v === "number" ? v : null;
    });
    if (values.some((v) => v === null)) {
      notComparable.push(row.label);
      continue;
    }
    const numbers = values as number[];
    const max = Math.max(...numbers);
    const min = Math.min(...numbers);
    componentGaps.push({
      key: row.key,
      label: row.label,
      gap: max - min,
      leader: subjects[numbers.indexOf(max)]?.name ?? "",
      laggard: subjects[numbers.indexOf(min)]?.name ?? "",
      values,
    });
  }
  componentGaps.sort((a, b) => b.gap - a.gap);
  return { scoreGap, ranksOverlap, componentGaps, notComparable };
}

// ---------------------------------------------------------------- présentation

export interface PresentationStep {
  id: string;
  title: string;
  /** Texte affiché au jury ; ne contient que des valeurs fournies par l'API. */
  text: string;
  /** Adresse (chemin et paramètres) de la page à montrer. */
  to: string;
  /** Identifiant de l'élément à amener à l'écran (sinon haut de page). */
  anchor?: string;
}

const fmt = (n: number | null | undefined) => (typeof n === "number" ? n.toLocaleString("fr-FR", { maximumFractionDigits: 1 }) : "—");

/**
 * Parcours de démonstration construit à partir des données réelles : vue régionale, territoire
 * en tête, territoire le plus fragile, fiche, comparaison, profils, décisions.
 */
export function buildPresentationSteps(
  ranking: readonly RankingItem[],
  summary: AnalyticsSummaryResponse | null | undefined,
  highPriorityCount: number | null,
): PresentationStep[] {
  const first = ranking[0];
  const last = ranking[ranking.length - 1];
  const middle = ranking[Math.floor((ranking.length - 1) / 2)];
  const region = summary?.region_summary;
  const steps: PresentationStep[] = [
    {
      id: "region",
      title: "La région d'un coup d'œil",
      text:
        region?.regional_tpi !== null && region?.regional_tpi !== undefined
          ? `Pulse Score régional : ${fmt(region.regional_tpi)} / 100, ${fmt(region.spread_top_bottom)} points d'écart entre le premier et le dernier des ${ranking.length} territoires. La carte colore chaque territoire selon son score.`
          : `${ranking.length} territoires classés selon leur Pulse Score, calculé par le module d'analyse.`,
      to: "/",
    },
  ];
  if (first) {
    steps.push({
      id: "leader",
      title: `En tête : ${first.territory_name}`,
      text: `${fmt(first.pulse_score)} / 100, 1er sur ${ranking.length}${intervalText(first.rank_interval)}. La carte zoome sur le territoire et le panneau détaille sa lecture par le moteur.`,
      to: `/?t=${encodeURIComponent(first.territory_id)}`,
      anchor: "exploration",
    });
  }
  if (last && last !== first) {
    steps.push(
      {
        id: "fragile",
        title: `Le plus fragile : ${last.territory_name}`,
        text: `${fmt(last.pulse_score)} / 100, ${last.position}e sur ${ranking.length}${intervalText(last.rank_interval)}. C'est ici que les recommandations du moteur sont les plus nombreuses.`,
        to: `/?t=${encodeURIComponent(last.territory_id)}`,
        anchor: "exploration",
      },
      {
        id: "sheet",
        title: `Comprendre ${last.territory_name}`,
        text: "Fiche complète : score et rang, composantes mesurées et non mesurées, forces, points de vigilance, recommandations et indicateurs sources.",
        to: `/territoires/${encodeURIComponent(last.territory_id)}?t=${encodeURIComponent(last.territory_id)}`,
      },
    );
  }
  if (first && last && middle && new Set([first, middle, last]).size >= 2) {
    const ids = [...new Set([first, middle, last].map((t) => t.territory_id))];
    steps.push({
      id: "compare",
      title: "Comparer en un clic",
      text: "Studio de comparaison : scores et intervalles de rang, écarts sur les composantes mesurées, exposition aux chocs extérieurs.",
      to: `/comparer?ids=${ids.map(encodeURIComponent).join(",")}&t=${encodeURIComponent(first.territory_id)}`,
    });
  }
  const stress = summary?.stress_test;
  const exposed = stress ? vulnerabilityExtremes(stress)?.mostVulnerable : undefined;
  if (stress && exposed) {
    const worstKey = stress.territories[exposed.id]?.worst_scenario ?? "";
    const scenarioCount = Object.keys(stress.scenarios).length;
    const favourable = Object.values(stress.scenarios).filter((s) => s.positive).length;
    steps.push({
      id: "crash",
      title: "Crash test géopolitique",
      text: `${stress.headline ?? `${exposed.name} est le territoire le plus exposé aux chocs extérieurs.`} ${scenarioCount} scénarios simulés par le moteur, dont ${favourable} favorable. Ce sont des simulations de stress, pas des prévisions.`,
      to: `/crash-test?scenario=${encodeURIComponent(worstKey)}&t=${encodeURIComponent(exposed.id)}`,
      anchor: "comparateur",
    });
  }
  steps.push(
    {
      id: "profiles",
      title: "Profils de territoires",
      text: "Matrice territoires × composantes et nuage de points : les profils atypiques ressortent par la forme, chaque variable n'est proposée que si elle est mesurée.",
      to: "/analyses",
    },
    {
      id: "decisions",
      title: "Décider",
      text:
        highPriorityCount !== null
          ? `${highPriorityCount} recommandation${highPriorityCount > 1 ? "s" : ""} de priorité haute du moteur, classées par territoire. Ce sont des pistes à étudier, pas des décisions automatiques.`
          : "Recommandations du moteur classées par priorité : des pistes à étudier, pas des décisions automatiques.",
      to: "/decisions?priorite=high",
    },
  );
  return steps;
}

function intervalText(interval: number[] | null | undefined): string {
  if (!interval || interval.length !== 2) return "";
  const [low, high] = interval;
  return low === high ? ", rang stable quels que soient les poids" : `, rang possible ${low} à ${high} selon les poids`;
}
