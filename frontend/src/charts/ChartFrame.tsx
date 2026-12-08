import { useRef, useState, type CSSProperties, type ReactNode } from "react";

import { Button } from "../components/ui/Button";
import { Icon } from "../components/ui/Icon";
import { cn } from "../lib/cn";
import { downloadCsv, downloadPng, slugify, toCsv, type CsvValue } from "../lib/export";

export interface CsvExport {
  headers: string[];
  rows: CsvValue[][];
}

interface ChartFrameProps {
  /** Le message du graphique, pas seulement son sujet. */
  title: string;
  subtitle?: ReactNode;
  /** Contrôles propres au graphique (sélecteurs d'axes, tri…). */
  controls?: ReactNode;
  legend?: ReactNode;
  footnote?: ReactNode;
  csv?: CsvExport;
  children: ReactNode;
  className?: string;
  delay?: number;
}

/** Cadre commun des graphiques : titre, contrôles, légende, export PNG et CSV, provenance. */
export function ChartFrame({ title, subtitle, controls, legend, footnote, csv, children, className, delay = 0 }: ChartFrameProps) {
  const figureRef = useRef<HTMLElement | null>(null);
  const [busy, setBusy] = useState(false);
  const name = slugify(title);
  const style: CSSProperties = { animationDelay: `${delay * 70}ms` };

  const exportPng = async () => {
    if (!figureRef.current) return;
    setBusy(true);
    try {
      await downloadPng(figureRef.current, `${name}.png`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <figure ref={figureRef} className={cn("card flex min-w-0 flex-col animate-rise", className)} style={style}>
      <header className="flex flex-wrap items-start justify-between gap-3 px-5 pt-5">
        <div className="max-w-[70ch]">
          <figcaption className="text-lead font-semibold text-ink">{title}</figcaption>
          {subtitle && <p className="mt-1 text-small text-ink-2">{subtitle}</p>}
        </div>
        <div className="flex items-center gap-1" data-export-ignore>
          {csv && (
            <Button variant="ghost" onClick={() => downloadCsv(`${name}.csv`, toCsv(csv.headers, csv.rows))} title="Télécharger les données affichées (CSV)">
              <Icon name="download" />
              CSV
            </Button>
          )}
          <Button variant="ghost" onClick={exportPng} disabled={busy} title="Télécharger l'image du graphique (PNG)">
            <Icon name="download" />
            PNG
          </Button>
        </div>
      </header>
      {controls && <div className="flex flex-wrap items-end gap-3 px-5 pt-4">{controls}</div>}
      <div className="relative min-w-0 px-5 pt-4 pb-5">{children}</div>
      {legend && <div className="flex flex-wrap items-center gap-x-5 gap-y-2 px-5 pb-4 text-caption text-ink-2">{legend}</div>}
      {footnote && <footer className="mt-auto border-t border-line px-5 py-3 text-caption text-ink-3">{footnote}</footer>}
    </figure>
  );
}
