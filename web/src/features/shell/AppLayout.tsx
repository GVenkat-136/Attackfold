import { AppShell } from "@astryxdesign/core/AppShell";
import { Banner } from "@astryxdesign/core/Banner";
import { useCallback, useEffect, useRef, useState } from "react";
import { Outlet, useLocation } from "react-router";

import type { MeResponse } from "../../types/api";
import { loadSession, signOut, type SignOutResult } from "../auth/session";
import { hubIdFrom } from "./navigation";
import { Sidebar } from "./Sidebar";
import { WorkspaceContext } from "./workspace";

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

  async function leave(path: string) {
    setProblem(null);
    const result = await signOut(path);
    if (result === "done") window.location.assign("/");
    else setProblem(result);
  }

  return (
    <WorkspaceContext.Provider value={{ me, hub, refresh, showHub: setShownHubId, leave }}>
      <AppShell sideNav={<Sidebar />} variant="section" contentPadding={0}>
        <div ref={page} className="mx-auto w-full max-w-4xl px-4 py-6 sm:px-8 sm:py-8">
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
      </AppShell>
    </WorkspaceContext.Provider>
  );
}
