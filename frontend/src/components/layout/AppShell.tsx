import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router";

import { usePresentation } from "../../context/Presentation";
import { cn } from "../../lib/cn";
import { DataNatureBadge } from "../data/DataNatureBadge";
import { WarningStrip } from "../data/WarningStrip";
import { Icon } from "../ui/Icon";
import { GlobalFilters } from "./GlobalFilters";
import { GlobalSearch } from "./GlobalSearch";
import { PresentationBar } from "./PresentationBar";
import { Sidebar } from "./Sidebar";

const COLLAPSE_KEY = "tp.sidebar.collapsed";

function readCollapsed(): boolean {
  try {
    return window.localStorage.getItem(COLLAPSE_KEY) === "1";
  } catch {
    return false;
  }
}

/** Structure commune : navigation latérale, barre de recherche et de filtres, contenu animé. */
export function AppShell() {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(readCollapsed);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const presentation = usePresentation();
  const presenting = presentation.active;

  useEffect(() => {
    try {
      window.localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0");
    } catch {
      /* stockage indisponible : préférence non conservée */
    }
  }, [collapsed]);

  useEffect(() => setDrawerOpen(false), [location.pathname]);

  return (
    <div className="flex min-h-dvh">
      <a
        href="#contenu"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-control focus:bg-surface focus:px-3 focus:py-2"
      >
        Aller au contenu
      </a>

      {/* Navigation : colonne fixe sur grand écran, tiroir sur mobile ; masquée en présentation */}
      {!presenting && (
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 border-r border-line bg-paper/95 backdrop-blur transition-[width,transform] duration-300 lg:sticky lg:top-0 lg:h-dvh lg:translate-x-0",
          collapsed ? "lg:w-20" : "lg:w-64",
          drawerOpen ? "w-72 translate-x-0" : "w-72 -translate-x-full",
        )}
      >
        <Sidebar collapsed={collapsed && !drawerOpen} onToggle={() => setCollapsed((c) => !c)} onNavigate={() => setDrawerOpen(false)} />
      </aside>
      )}
      {drawerOpen && !presenting && <button type="button" aria-label="Fermer la navigation" className="fixed inset-0 z-30 bg-paper/70 animate-fade lg:hidden" onClick={() => setDrawerOpen(false)} />}

      <div className="flex min-w-0 flex-1 flex-col">
        <WarningStrip />
        {!presenting && (
        <header className="sticky top-0 z-20 border-b border-line bg-paper/75 backdrop-blur-md">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6">
            <button type="button" onClick={() => setDrawerOpen(true)} className="rounded-control p-2 text-ink-2 hover:bg-surface-2 hover:text-ink lg:hidden" aria-label="Ouvrir la navigation">
              <Icon name="menu" className="size-5" />
            </button>
            <GlobalSearch />
            <GlobalFilters className="ml-auto hidden xl:flex" />
            <div className="ml-auto flex items-center gap-2 xl:ml-0">
              <button
                type="button"
                onClick={presentation.start}
                disabled={presentation.steps.length === 0}
                className="hidden items-center gap-1.5 rounded-control border border-focus/60 bg-focus-wash px-3 py-1.5 text-small font-medium text-focus-strong transition-all hover:border-focus hover:bg-focus/25 active:scale-[0.98] disabled:opacity-50 sm:inline-flex"
                title="Parcours guidé pour présenter la plateforme"
              >
                <Icon name="present" /> Présenter
              </button>
              <DataNatureBadge />
            </div>
          </div>
          <GlobalFilters className="border-t border-line px-4 py-2 sm:px-6 xl:hidden" />
        </header>
        )}
        <main id="contenu" className={cn("mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6 lg:py-8", presenting && "pb-56 sm:pb-48")}>
          {/* Transition d'entrée à chaque page ; la recherche (?t=…) ne rejoue pas l'animation */}
          <div key={location.pathname} className="page-enter">
            <Outlet />
          </div>
        </main>
        {presenting && <PresentationBar />}
        {!presenting && (
        <footer className="border-t border-line">
          <div className="mx-auto max-w-[1400px] px-4 py-4 text-caption text-ink-3 sm:px-6">
            Territorial Pulse — prototype de hackathon. Scores et recommandations sont des aides à l'analyse produites par le
            module d'analyse, pas des décisions. Provenance et limites : page Méthodologie.
          </div>
        </footer>
        )}
      </div>
    </div>
  );
}
