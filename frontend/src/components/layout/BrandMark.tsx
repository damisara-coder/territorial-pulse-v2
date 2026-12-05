import { Link } from "react-router";

/** Hauteurs purement graphiques : la logomarque ne représente aucune donnée. */
const BAR_HEIGHTS = [8, 13, 6, 18, 10, 15, 7, 11];

/** Logomarque : huit barres, une par territoire du panel, réunies en un même signal. */
export function BrandMark({ compact = false }: { compact?: boolean }) {
  return (
    <Link to="/" className="flex items-center gap-3 rounded-control" aria-label="Territorial Pulse, retour à la carte territoriale">
      <svg viewBox="0 0 32 32" className="size-9 shrink-0" aria-hidden="true">
        <defs>
          <linearGradient id="brand-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#0d9488" />
            <stop offset="1" stopColor="#8b5cf6" />
          </linearGradient>
        </defs>
        <rect width="32" height="32" rx="8" fill="url(#brand-bg)" />
        <g fill="#ffffff">
          {BAR_HEIGHTS.map((h, i) => (
            <rect key={i} x={4.6 + i * 3.1} y={25 - h} width="2" height={h} rx="1" />
          ))}
        </g>
      </svg>
      {!compact && (
        <span className="flex flex-col leading-tight">
          <span className="text-body font-semibold tracking-tight text-ink">Territorial Pulse</span>
          <span className="text-caption text-ink-3">Intelligence territoriale</span>
        </span>
      )}
    </Link>
  );
}
