import type { Role } from "../../types/api";

export type IconName =
  | "overview" | "members" | "plan" | "integrations" | "sweeps"
  | "findings" | "fixes" | "assistant" | "profile";

export type NavEntry = {
  /** The part of the address after the Hub, or the whole address for account pages. */
  path: string;
  label: string;
  icon: IconName;
  ownerOnly?: boolean;
};

// Screens follow docs/UX-and-Screen-Design-Document.md.
export const WORKSPACE: NavEntry[] = [
  { path: "", label: "Overview", icon: "overview" },
  { path: "members", label: "Members", icon: "members", ownerOnly: true },
  { path: "plan", label: "Plan and Usage", icon: "plan", ownerOnly: true },
];

/** Screens with nothing working behind them yet. */
export const IN_PROGRESS: NavEntry[] = [
  { path: "sweeps", label: "Sweeps", icon: "sweeps" },
  { path: "findings", label: "Findings", icon: "findings" },
  { path: "fixes", label: "Fix Pull Requests", icon: "fixes" },
  { path: "assistant", label: "Assistant", icon: "assistant" },
  { path: "integrations", label: "Integrations", icon: "integrations", ownerOnly: true },
];

export function visibleTo(entries: NavEntry[], role: Role | undefined): NavEntry[] {
  return entries.filter((entry) => !entry.ownerOnly || role === "owner");
}

export function hubHref(hubId: string, path: string): string {
  return path ? `/hubs/${hubId}/${path}` : `/hubs/${hubId}`;
}

/** Scope and Asset pages belong to the Overview, so it stays highlighted on them. */
export function isActive(pathname: string, hubId: string, path: string): boolean {
  if (path) return pathname === hubHref(hubId, path);
  return pathname === hubHref(hubId, "") || /^\/(scopes|assets)\//.test(pathname);
}

export function hubIdFrom(pathname: string): string | null {
  const id = /^\/hubs\/([^/]+)/.exec(pathname)?.[1];
  return id && id !== "new" ? id : null;
}
