import { Avatar } from "@astryxdesign/core/Avatar";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import { LOGOUT_ALL_PATH, LOGOUT_PATH } from "../../features/auth/authPaths";
import { signOut, type SignOutResult } from "../../features/auth/session";
import type { HubSummary, MeResponse, Role } from "../../types/api";

const ROLE_NAMES: Record<Role, string> = {
  owner: "Owner",
  operator: "Operator",
  auditor: "Auditor",
};

function planText(hub: HubSummary): string {
  const plan = hub.plan === "pro" ? "Pro" : "Free";
  if (!hub.trial_ends_at) return `${plan} plan`;
  const ends = new Date(hub.trial_ends_at).toLocaleDateString("en-US", { dateStyle: "medium" });
  return `${plan} trial, ends ${ends}`;
}

// A first view after sign-in. The Hub overview screen replaces it later.
export function SignedInPage({ me }: { me: MeResponse }) {
  const [pending, setPending] = useState<string | null>(null);
  const [problem, setProblem] = useState<Exclude<SignOutResult, "done"> | null>(null);

  async function leave(path: string) {
    setPending(path);
    setProblem(null);
    const result = await signOut(path);
    if (result === "done") {
      window.location.assign("/");
      return;
    }
    setPending(null);
    setProblem(result);
  }

  return (
    <main className="flex min-h-screen flex-col items-center gap-6 bg-body px-4 py-12 text-primary">
      <Avatar src={me.user.avatar_url ?? undefined} name={me.user.name} size={96} tooltip={false} />
      <Heading level={1} justify="center">
        Welcome, {me.user.name}
      </Heading>
      <Text as="p" color="secondary" display="block" justify="center">
        Signed in as {me.user.email}
      </Text>
      {me.hubs.length === 0 ? (
        <Text as="p">You are not a member of any Hub yet.</Text>
      ) : (
        <ul className="flex w-full max-w-md flex-col gap-4">
          {me.hubs.map((hub) => (
            <li key={hub.id} className="flex flex-col gap-1 border-t border-border pt-4">
              <Heading level={2} className="text-base">
                {hub.name}
              </Heading>
              <Text color="secondary">
                {ROLE_NAMES[hub.role]}. {planText(hub)}.
              </Text>
            </li>
          ))}
        </ul>
      )}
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
      <div className="flex flex-wrap justify-center gap-3">
        <Button
          label="Sign Out"
          variant="primary"
          isLoading={pending === LOGOUT_PATH}
          onClick={() => void leave(LOGOUT_PATH)}
        />
        <Button
          label="Sign Out Everywhere"
          isLoading={pending === LOGOUT_ALL_PATH}
          onClick={() => void leave(LOGOUT_ALL_PATH)}
        />
      </div>
    </main>
  );
}
