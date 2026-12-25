import type { Role } from "../../types/api";

export type IconName =
  | "overview" | "members" | "plan" | "integrations" | "sweeps"
  | "findings" | "fixes" | "assistant" | "profile"
  | "assets" | "activity" | "reports"
  | "scopes" | "search" | "bell"
  | "settings" | "preferences" | "help" | "plus" | "chevrons";

export type NavEntry = {
  /** The part of the address after the Hub, or the whole address for account pages. */
  path: string;
  label: string;
  icon: IconName;
  ownerOnly?: boolean;
};

// Screens follow docs/UX-and-Screen-Design-Document.md. Scopes sit under Overview.
export const WORKSPACE: NavEntry[] = [
  { path: "", label: "Overview", icon: "overview" },
  { path: "activity", label: "Activity", icon: "activity" },
];

export const MANAGE: NavEntry[] = [
  { path: "members", label: "Members", icon: "members", ownerOnly: true },
  { path: "plan", label: "Plan and Usage", icon: "plan", ownerOnly: true },
  { path: "integrations", label: "Integrations", icon: "integrations", ownerOnly: true },
];

/** Screens with nothing working behind them yet. */
export const IN_PROGRESS: NavEntry[] = [
  { path: "reports", label: "Reports", icon: "reports" },
  { path: "fixes", label: "Fix Pull Requests", icon: "fixes" },
  { path: "assistant", label: "Assistant", icon: "assistant" },
];

/** Reached from the Overview and from search, not from the sidebar. */
export const LINKED: NavEntry[] = [
  { path: "assets", label: "Assets", icon: "assets" },
  { path: "findings", label: "Findings", icon: "findings" },
  { path: "sweeps", label: "Sweeps", icon: "sweeps" },
];

/** Reached from the account menu at the bottom of the sidebar. */
export const ACCOUNT: { path: string; label: string; icon: IconName }[] = [
  { path: "/profile", label: "Profile", icon: "profile" },
  { path: "/settings", label: "Settings", icon: "settings" },
  { path: "/preferences", label: "Preferences", icon: "preferences" },
  { path: "/help", label: "Help & Support", icon: "help" },
];

export function visibleTo(entries: NavEntry[], role: Role | undefined): NavEntry[] {
  return entries.filter((entry) => !entry.ownerOnly || role === "owner");
}

export function hubHref(hubId: string, path: string): string {
  return path ? `/hubs/${hubId}/${path}` : `/hubs/${hubId}`;
}

export function isActive(pathname: string, hubId: string, path: string): boolean {
  return pathname === hubHref(hubId, path);
}

export type Crumb = { label: string; href?: string };

/** The Scope a page belongs to, from its address or from its breadcrumbs. */
export function activeScopeId(pathname: string, crumbs: Crumb[]): string | null {
  const addresses = [pathname, ...crumbs.map((crumb) => crumb.href ?? "")];
  for (const address of addresses) {
    const id = /^\/scopes\/([^/]+)/.exec(address)?.[1];
    if (id) return id;
  }
  return null;
}

/** Shown while a page loads or fails, before it can name itself. */
export function defaultCrumbs(pathname: string, hub?: { id: string; name: string }): Crumb[] {
  const account = ACCOUNT.find((item) => item.path === pathname);
  if (account) return [{ label: "Account" }, { label: account.label }];
  if (pathname === "/hubs/new") return [{ label: "Create a Hub" }];
  if (!hub) return [];
  const home = { label: hub.name, href: hubHref(hub.id, "") };
  const entry = [...WORKSPACE, ...MANAGE, ...IN_PROGRESS, ...LINKED].find(
    (item) => item.path && pathname === hubHref(hub.id, item.path),
  );
  if (entry) return [home, { label: entry.label }];
  if (pathname.startsWith("/scopes/")) return [home, { label: "Scope" }];
  if (pathname.startsWith("/assets/")) return [home, { label: "Asset" }];
  if (pathname.startsWith("/sweeps/")) return [home, { label: "Sweep" }];
  return [{ label: hub.name }];
}

export function hubIdFrom(pathname: string): string | null {
  const id = /^\/hubs\/([^/]+)/.exec(pathname)?.[1];
  return id && id !== "new" ? id : null;
}
