import { LinkProvider } from "@astryxdesign/core/Link";
import type { ComponentProps } from "react";
import { BrowserRouter, Link as RouterLink, Navigate, Route, Routes } from "react-router";

import { AppLayout } from "../features/shell/AppLayout";
import { useWorkspace } from "../features/shell/workspace";
import type { MeResponse } from "../types/api";
import { HelpPage } from "./account/HelpPage";
import { PreferencesPage } from "./account/PreferencesPage";
import { ProfilePage } from "./account/ProfilePage";
import { SettingsPage } from "./account/SettingsPage";
import { AssetPage } from "./asset/AssetPage";
import { FindingPage } from "./finding/FindingPage";
import { ActivityPage } from "./hub/ActivityPage";
import { AssetsPage } from "./hub/AssetsPage";
import { FeaturePage } from "./hub/FeaturePage";
import { FEATURES, type FeatureName } from "./hub/features";
import { FindingsPage } from "./hub/FindingsPage";
import { IntegrationsPage } from "./hub/IntegrationsPage";
import { SweepsPage } from "./hub/SweepsPage";
import { SbomPage } from "./sweep/SbomPage";
import { SweepPage } from "./sweep/SweepPage";
import { HubPage } from "./hub/HubPage";
import { MembersPage } from "./hub/MembersPage";
import { NewHubPage } from "./hub/NewHubPage";
import { PlanPage } from "./hub/PlanPage";
import { NotFoundPage } from "./NotFoundPage";
import { NewAssetPage } from "./scope/NewAssetPage";
import { NewScopePage } from "./scope/NewScopePage";
import { ScopeMembersPage } from "./scope/ScopeMembersPage";
import { ScopePage } from "./scope/ScopePage";

// Lets Astryx links change page without reloading.
function AppLink({ href = "", ...props }: ComponentProps<"a">) {
  return <RouterLink to={href} {...props} />;
}

function Home() {
  const { hub } = useWorkspace();
  return <Navigate to={hub ? `/hubs/${hub.id}` : "/hubs/new"} replace />;
}

export function SignedInRoutes({ initial }: { initial: MeResponse }) {
  return (
    <BrowserRouter>
      <LinkProvider component={AppLink}>
        <Routes>
          <Route element={<AppLayout initial={initial} />}>
            <Route index element={<Home />} />
            <Route path="hubs/new" element={<NewHubPage />} />
            <Route path="hubs/:hubId" element={<HubPage />} />
            <Route path="hubs/:hubId/scopes/new" element={<NewScopePage />} />
            <Route path="scopes/:scopeId/assets/new" element={<NewAssetPage />} />
            <Route path="hubs/:hubId/members" element={<MembersPage />} />
            <Route path="hubs/:hubId/plan" element={<PlanPage />} />
            <Route path="hubs/:hubId/integrations" element={<IntegrationsPage />} />
            <Route path="hubs/:hubId/assets" element={<AssetsPage />} />
            <Route path="hubs/:hubId/activity" element={<ActivityPage />} />
            <Route path="hubs/:hubId/sweeps" element={<SweepsPage />} />
            <Route path="hubs/:hubId/findings" element={<FindingsPage />} />
            <Route path="sweeps/:sweepId" element={<SweepPage />} />
            <Route path="sweeps/:sweepId/sbom" element={<SbomPage />} />
            <Route path="findings/:findingId" element={<FindingPage />} />
            {(Object.keys(FEATURES) as FeatureName[]).map((name) => (
              <Route key={name} path={`hubs/:hubId/${name}`} element={<FeaturePage name={name} />} />
            ))}
            <Route path="scopes/:scopeId" element={<ScopePage />} />
            <Route path="scopes/:scopeId/members" element={<ScopeMembersPage />} />
            <Route path="assets/:assetId" element={<AssetPage />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="preferences" element={<PreferencesPage />} />
            <Route path="help" element={<HelpPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </LinkProvider>
    </BrowserRouter>
  );
}
