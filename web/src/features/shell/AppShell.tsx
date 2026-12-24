import { Avatar } from "@astryxdesign/core/Avatar";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { useState, type ReactNode } from "react";
import { useNavigate } from "react-router";

import type { MeResponse } from "../../types/api";
import { LOGOUT_ALL_PATH, LOGOUT_PATH } from "../auth/authPaths";
import { signOut, type SignOutResult } from "../auth/session";

type Props = { me: MeResponse; hubId: string | null; children: ReactNode };

export function AppShell({ me, hubId, children }: Props) {
  const navigate = useNavigate();
  const [problem, setProblem] = useState<Exclude<SignOutResult, "done"> | null>(null);

  async function leave(path: string) {
    setProblem(null);
    const result = await signOut(path);
    if (result === "done") window.location.assign("/");
    else setProblem(result);
  }

  return (
    <div className="flex min-h-screen flex-col bg-body text-primary">
      <header className="flex flex-wrap items-center gap-3 border-b border-border px-4 py-3 sm:px-8">
        <Text weight="bold" size="lg">
          Attackfold
        </Text>
        <div className="min-w-0 flex-1 sm:max-w-xs">
          <Selector
            label="Hub"
            isLabelHidden
            placeholder="Choose a Hub"
            options={[
              ...me.hubs.map((hub) => ({ value: hub.id, label: hub.name })),
              { value: "new", label: "Create a Hub" },
            ]}
            value={hubId ?? undefined}
            onChange={(value) => void navigate(value === "new" ? "/hubs/new" : `/hubs/${value}`)}
          />
        </div>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <Avatar src={me.user.avatar_url ?? undefined} name={me.user.name} size={32} />
          <Button label="Sign Out" size="sm" onClick={() => void leave(LOGOUT_PATH)} />
          <Button
            label="Sign Out Everywhere"
            size="sm"
            variant="ghost"
            onClick={() => void leave(LOGOUT_ALL_PATH)}
          />
        </div>
      </header>
      <main className="mx-auto flex w-full max-w-3xl flex-col gap-8 px-4 py-8">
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
        {children}
      </main>
    </div>
  );
}
