import { BrowserRouter, Route, Routes } from "react-router";

import { AppShell } from "./components/layout/AppShell";
import { DataStatusProvider } from "./context/DataStatusContext";
import { ComparePage } from "./pages/ComparePage";
import { MethodologyPage } from "./pages/MethodologyPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import { TerritoryIndexPage, TerritoryPage } from "./pages/TerritoryPage";

export function App() {
  return (
    <BrowserRouter>
      <DataStatusProvider>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<OverviewPage />} />
            <Route path="territoires" element={<TerritoryIndexPage />} />
            <Route path="territoires/:territoryId" element={<TerritoryPage />} />
            <Route path="comparer" element={<ComparePage />} />
            <Route path="recommandations" element={<RecommendationsPage />} />
            <Route path="methodologie" element={<MethodologyPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </DataStatusProvider>
    </BrowserRouter>
  );
}
