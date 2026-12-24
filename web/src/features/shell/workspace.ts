import { createContext, useContext, useEffect } from "react";

import type { HubSummary, MeResponse } from "../../types/api";

export type Workspace = {
  me: MeResponse;
  /** The Hub the sidebar is showing. */
  hub: HubSummary | undefined;
  /** Reloads the signed-in user after a Hub is added or renamed. */
  refresh: () => Promise<void>;
  /** Scope and Asset addresses do not name their Hub, so their pages report it. */
  showHub: (hubId: string) => void;
  leave: (logoutPath: string) => Promise<void>;
};

export const WorkspaceContext = createContext<Workspace | null>(null);

export function useWorkspace(): Workspace {
  const workspace = useContext(WorkspaceContext);
  if (!workspace) throw new Error("useWorkspace is only for signed-in pages");
  return workspace;
}

export function useShowHub(hubId: string | null): void {
  const { showHub } = useWorkspace();
  useEffect(() => {
    if (hubId) showHub(hubId);
  }, [hubId, showHub]);
}
