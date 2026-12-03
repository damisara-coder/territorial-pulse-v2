import { Link } from "react-router";

/** Hauteurs purement graphiques : la logomarque ne représente aucune donnée. */
const BAR_HEIGHTS = [8, 13, 6, 18, 10, 15, 7, 11];

/** Logomarque : huit barres, une par territoire du panel, réunies en un même signal. */
export function BrandMark() {
  return (
    <Link to="/" className="flex items-center gap-3 rounded-control" aria-label="Territorial Pulse, retour à la vue d'ensemble">
      <svg viewBox="0 0 32 32" className="size-9 shrink-0" aria-hidden="true">
        <rect width="32" height="32" rx="7" className="fill-pulse-strong" />
        <g className="fill-surface">
          {BAR_HEIGHTS.map((h, i) => (
            <rect key={i} x={4.6 + i * 3.1} y={25 - h} width="2" height={h} rx="1" />
          ))}
        </g>
      </svg>
      <span className="flex flex-col leading-tight">
        <span className="text-lead font-semibold tracking-tight text-ink">Territorial Pulse</span>
        <span className="hidden text-caption text-ink-2 sm:block">Baromètre de l'économie territoriale</span>
      </span>
    </Link>
  );
}
