/** Which Scopes the sidebar lists, so a Hub with hundreds stays usable. */

export const SIDEBAR_SCOPES = 5;
const KEEP = 20;
const KEY = "attackfold-recent-scopes";

/** The most recently opened first, then by name as the server sent them. */
export function sidebarScopes<T extends { id: string }>(scopes: T[], recent: string[]): T[] {
  const opened = recent.flatMap((id) => scopes.filter((scope) => scope.id === id));
  const rest = scopes.filter((scope) => !recent.includes(scope.id));
  return [...opened, ...rest].slice(0, SIDEBAR_SCOPES);
}

export function opened(recent: string[], id: string): string[] {
  return [id, ...recent.filter((other) => other !== id)].slice(0, KEEP);
}

// Only ids, kept in this browser. Without storage the list is simply by name.
export function loadRecent(): string[] {
  try {
    const stored: unknown = JSON.parse(window.localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(stored) ? stored.filter((id) => typeof id === "string") : [];
  } catch {
    return [];
  }
}

export function saveRecent(recent: string[]): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(recent));
  } catch {
    // Storage can be full or turned off.
  }
}
