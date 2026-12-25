import { AppShell } from "@astryxdesign/core/AppShell";
import { Banner } from "@astryxdesign/core/Banner";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Outlet, useLocation } from "react-router";

import type { MeResponse, ScopeSummary } from "../../types/api";
import { useResource } from "../api/useResource";
import { loadSession, signOut, type SignOutResult } from "../auth/session";
import { defaultCrumbs, hubIdFrom, type Crumb } from "./navigation";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { WorkspaceContext } from "./workspace";

// The Scope pages use the whole width, so their two-column form has room.
const isWide = (pathname: string) => /\/scopes\/[^/]+$|\/assets(\/[^/]+)?$/.test(pathname);

/** The frame every signed-in page shares. Pages render in the outlet. */
export function AppLayout({ initial }: { initial: MeResponse }) {
  const [me, setMe] = useState(initial);
  const [shownHubId, setShownHubId] = useState<string | null>(null);
  const [problem, setProblem] = useState<Exclude<SignOutResult, "done"> | null>(null);
  const { pathname } = useLocation();
  const page = useRef<HTMLDivElement>(null);

  const hubInAddress = hubIdFrom(pathname);
  useEffect(() => {
    if (hubInAddress) setShownHubId(hubInAddress);
  }, [hubInAddress]);
  // A new page starts at the top.
  useEffect(() => {
    page.current?.scrollIntoView({ block: "start" });
  }, [pathname]);

  const wanted = hubInAddress ?? shownHubId;
  const hub = me.hubs.find((item) => item.id === wanted) ?? me.hubs[0];

  const refresh = useCallback(async () => {
    const session = await loadSession();
    if (session.status === "signedIn") setMe(session.me);
  }, []);

  const scopeList = useResource<ScopeSummary[]>(hub ? `/api/v1/hubs/${hub.id}/scopes` : null);
  const reloadScopes = scopeList.reload;
  const scopes = useMemo(() => (scopeList.result?.ok ? scopeList.result.data : []), [scopeList.result]);
  // A Scope may have been created or removed on the page just left.
  useEffect(() => {
    void reloadScopes();
  }, [pathname, reloadScopes]);

  const [named, setNamed] = useState<{ pathname: string; crumbs: Crumb[] } | null>(null);
  const setCrumbs = useCallback(
    (path: string, crumbs: Crumb[]) => setNamed({ pathname: path, crumbs }),
    [],
  );
  const crumbs = named?.pathname === pathname ? named.crumbs : defaultCrumbs(pathname, hub);

  async function leave(path: string) {
    setProblem(null);
    const result = await signOut(path);
    if (result === "done") window.location.assign("/");
    else setProblem(result);
  }

  return (
    <WorkspaceContext.Provider
      value={{
        me,
        hub,
        refresh,
        showHub: setShownHubId,
        leave,
        scopes,
        reloadScopes,
        crumbs,
        setCrumbs,
      }}
    >
      <AppShell
        sideNav={<Sidebar />}
        // The toggle lives in our own header, so phones get one bar, not two.
        mobileNav={{ hasToggle: false }}
        variant="section"
        contentPadding={0}
      >
        <div ref={page}>
          <TopBar />
          <div className={`mx-auto w-full px-4 py-6 sm:px-8 sm:py-8 ${isWide(pathname) ? "" : "max-w-5xl"}`}>
          {problem === "failed" && (
            <Banner status="error" role="alert" title="Sign-out did not finish" description="Try again." />
          )}
          {problem === "sessionEnded" && (
            <Banner
              status="error"
              role="alert"
              title="Your other devices are still signed in"
              description="Your session here had ended. Reload, sign in, then choose Sign Out Everywhere again."
            />
          )}
          {/* The key restarts the fade, and clears page state between addresses. */}
          <div key={pathname} className="page-enter flex flex-col gap-8">
            <Outlet />
          </div>
          </div>
        </div>
      </AppShell>
    </WorkspaceContext.Provider>
  );
}
