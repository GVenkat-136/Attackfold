import { LinkProvider } from "@astryxdesign/core/Link";
import { useState, type ComponentProps } from "react";
import { BrowserRouter, Link as RouterLink, Navigate, Route, Routes, useMatch } from "react-router";

import { loadSession } from "../features/auth/session";
import { AppShell } from "../features/shell/AppShell";
import { LoadError } from "../features/shell/States";
import type { MeResponse } from "../types/api";
import { AssetPage } from "./asset/AssetPage";
import { HubPage } from "./hub/HubPage";
import { NewHubPage } from "./hub/NewHubPage";
import { ScopeMembersPage } from "./scope/ScopeMembersPage";
import { ScopePage } from "./scope/ScopePage";

// Lets Astryx links change page without reloading.
function AppLink({ href = "", ...props }: ComponentProps<"a">) {
  return <RouterLink to={href} {...props} />;
}

export function SignedInRoutes({ initial }: { initial: MeResponse }) {
  return (
    <BrowserRouter>
      <LinkProvider component={AppLink}>
        <Screens initial={initial} />
      </LinkProvider>
    </BrowserRouter>
  );
}

function Screens({ initial }: { initial: MeResponse }) {
  const [me, setMe] = useState(initial);
  const [scopeHubId, setScopeHubId] = useState<string | null>(null);
  const hubMatch = useMatch("/hubs/:hubId");
  const hubId = hubMatch ? (hubMatch.params.hubId ?? null) : scopeHubId;

  async function refresh() {
    const session = await loadSession();
    if (session.status === "signedIn") setMe(session.me);
  }

  const home = me.hubs[0] ? `/hubs/${me.hubs[0].id}` : "/hubs/new";

  return (
    <AppShell me={me} hubId={hubId}>
      <Routes>
        <Route path="/" element={<Navigate to={home} replace />} />
        <Route path="/hubs/new" element={<NewHubPage onHubsChanged={refresh} />} />
        <Route path="/hubs/:hubId" element={<HubPage key={hubId} onHubsChanged={refresh} />} />
        <Route path="/scopes/:scopeId" element={<ScopePage onHubKnown={setScopeHubId} />} />
        <Route path="/scopes/:scopeId/members" element={<ScopeMembersPage onHubKnown={setScopeHubId} />} />
        <Route path="/assets/:assetId" element={<AssetPage onHubKnown={setScopeHubId} />} />
        <Route
          path="*"
          element={<LoadError status={404} message="We could not find that page." onRetry={() => {}} />}
        />
      </Routes>
    </AppShell>
  );
}
