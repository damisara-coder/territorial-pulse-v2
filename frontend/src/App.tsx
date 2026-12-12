import { BrowserRouter, Route, Routes } from "react-router";

import { AppShell } from "./components/layout/AppShell";
import { DataStatusProvider } from "./context/DataStatusContext";
import { PresentationProvider } from "./context/Presentation";
import { AnalysesPage } from "./pages/AnalysesPage";
import { ComparePage } from "./pages/ComparePage";
import { CrashTestPage } from "./pages/CrashTestPage";
import { NightLightsPage } from "./pages/NightLightsPage";
import { DecisionPage } from "./pages/DecisionPage";
import { MethodologyPage } from "./pages/MethodologyPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { OverviewPage } from "./pages/OverviewPage";
import { TerritoryIndexPage, TerritoryPage } from "./pages/TerritoryPage";

export function App() {
  return (
    <BrowserRouter>
      <DataStatusProvider>
        <PresentationProvider>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<OverviewPage />} />
            <Route path="analyses" element={<AnalysesPage />} />
            <Route path="comparer" element={<ComparePage />} />
            <Route path="crash-test" element={<CrashTestPage />} />
            <Route path="luminosite" element={<NightLightsPage />} />
            <Route path="decisions" element={<DecisionPage />} />
            {/* Ancienne adresse de la liste des recommandations : même contenu, même filtre ?priorite= */}
            <Route path="recommandations" element={<DecisionPage />} />
            <Route path="territoires" element={<TerritoryIndexPage />} />
            <Route path="territoires/:territoryId" element={<TerritoryPage />} />
            <Route path="methodologie" element={<MethodologyPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
        </PresentationProvider>
      </DataStatusProvider>
    </BrowserRouter>
  );
}
