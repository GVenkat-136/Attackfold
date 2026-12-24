import { useSyncExternalStore } from "react";

export type ThemeChoice = "system" | "light" | "dark";
export type SidebarChoice = "auto" | "open" | "collapsed";
export type Preferences = { theme: ThemeChoice; sidebar: SidebarChoice };

const KEY = "attackfold.preferences";
const DEFAULTS: Preferences = { theme: "system", sidebar: "auto" };

/** Anything unexpected in storage falls back to the defaults. */
export function parsePreferences(raw: string | null): Preferences {
  try {
    const saved = JSON.parse(raw ?? "{}") as Partial<Preferences> | null;
    return {
      theme: ["system", "light", "dark"].includes(saved?.theme ?? "") ? saved!.theme! : DEFAULTS.theme,
      sidebar: ["auto", "open", "collapsed"].includes(saved?.sidebar ?? "")
        ? saved!.sidebar!
        : DEFAULTS.sidebar,
    };
  } catch {
    return DEFAULTS;
  }
}

const listeners = new Set<() => void>();
let current: Preferences | null = null;

function read(): Preferences {
  try {
    current ??= parsePreferences(window.localStorage.getItem(KEY));
  } catch {
    current = DEFAULTS; // Storage is blocked.
  }
  return current;
}

export function setPreferences(changes: Partial<Preferences>): void {
  current = { ...read(), ...changes };
  try {
    window.localStorage.setItem(KEY, JSON.stringify(current));
  } catch {
    // The choice still applies until the page is closed.
  }
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Kept in this browser only. */
export function usePreferences(): Preferences {
  return useSyncExternalStore(subscribe, read);
}
