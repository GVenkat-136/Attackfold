import { Skeleton } from "@astryxdesign/core/Skeleton";
import { lazy, Suspense, useEffect, useState } from "react";

import { loadSession, type Session } from "../features/auth/session";
import { LandingPage } from "./landing/LandingPage";

/** A signed-in person skips the landing page. */
// Loaded after sign-in, so the public landing page does not carry the whole app.
const SignedInRoutes = lazy(() =>
  import("./SignedInRoutes").then((module) => ({ default: module.SignedInRoutes })),
);

export function HomeRoute() {
  const [session, setSession] = useState<Session | null>(null);

  useEffect(() => {
    void loadSession().then(setSession);
  }, []);

  if (!session) {
    return (
      <main aria-busy="true" aria-label="Loading" className="flex min-h-screen flex-col items-center gap-4 bg-body px-4 py-20">
        <Skeleton width="min(100%, 32rem)" height={48} />
        <Skeleton width="min(80%, 20rem)" height={24} index={1} />
        <Skeleton width={220} height={40} index={2} />
      </main>
    );
  }
  if (session.status === "signedIn") return (
      <Suspense fallback={<div aria-busy="true" />}>
        <SignedInRoutes initial={session.me} />
      </Suspense>
    );
  return <LandingPage isServiceDown={session.status === "unreachable"} />;
}
