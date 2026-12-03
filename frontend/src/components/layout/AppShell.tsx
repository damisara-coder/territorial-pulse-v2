import { Outlet } from "react-router";

import { DataNatureBadge } from "../data/DataNatureBadge";
import { WarningStrip } from "../data/WarningStrip";
import { BrandMark } from "./BrandMark";
import { MainNav } from "./MainNav";

/** Structure commune à toutes les pages. */
export function AppShell() {
  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#contenu"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-10 focus:rounded-control focus:bg-surface focus:px-3 focus:py-2"
      >
        Aller au contenu
      </a>
      <WarningStrip />
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-[1200px] flex-col px-4 sm:px-8">
          <div className="flex flex-wrap items-center justify-between gap-3 pt-4 pb-2">
            <BrandMark />
            <DataNatureBadge />
          </div>
          <MainNav />
        </div>
      </header>
      <main id="contenu" className="mx-auto w-full max-w-[1200px] flex-1 px-4 py-8 sm:px-8">
        <Outlet />
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto max-w-[1200px] px-4 py-5 text-caption text-ink-3 sm:px-8">
          Territorial Pulse — prototype de hackathon. Scores et recommandations sont des aides à l'analyse, pas des
          décisions. Provenance et limites des données : page Méthodologie.
        </div>
      </footer>
    </div>
  );
}
