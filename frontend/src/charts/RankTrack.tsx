/** Rang (point violet) et rangs possibles selon les poids (bande), sur l'échelle 1…N du panel. */
export function RankTrack({ position, interval, total, large = false }: { position: number; interval: number[]; total: number; large?: boolean }) {
  const [low = position, high = position] = interval;
  const x = (rank: number) => ((rank - 1) / Math.max(1, total - 1)) * 100;
  return (
    <div className={large ? "relative mb-3 h-4" : "relative h-3"} aria-hidden="true">
      <div className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-line-strong" />
      <div className="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-focus/50" style={{ left: `${x(low)}%`, width: `${Math.max(1.5, x(high) - x(low))}%` }} />
      <div className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-paper bg-focus-strong" style={{ left: `${x(position)}%` }} />
      <span className="absolute -bottom-3 left-0 text-[9px] text-ink-3">1</span>
      <span className="absolute right-0 -bottom-3 text-[9px] text-ink-3">{total}</span>
    </div>
  );
}
