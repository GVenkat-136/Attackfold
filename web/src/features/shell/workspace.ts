import { createContext, useContext, useEffect } from "react";

import type { HubSummary, MeResponse, ScopeSummary } from "../../types/api";
import type { Crumb } from "./navigation";

export type Workspace = {
  me: MeResponse;
  /** The Hub the sidebar is showing. */
  hub: HubSummary | undefined;
  /** Reloads the signed-in user after a Hub is added or renamed. */
  refresh: () => Promise<void>;
  /** Scope and Asset addresses do not name their Hub, so their pages report it. */
  showHub: (hubId: string) => void;
  leave: (logoutPath: string) => Promise<void>;
  /** The Scopes of the shown Hub that this person can see. */
  scopes: ScopeSummary[];
  reloadScopes: () => Promise<void>;
  /** Breadcrumbs of the current page, shown in the header. */
  crumbs: Crumb[];
  setCrumbs: (pathname: string, crumbs: Crumb[]) => void;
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
