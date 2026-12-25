import type { IconName } from "./navigation";

// Small outline icons of our own, so no icon package is needed.
type Extra = "web" | "api" | "mobile" | "server" | "ai" | "package" | "code" | "live" | "tag" | "grid";
export type AnyIcon = IconName | Extra;

const PATHS: Record<AnyIcon, string> = {
  web: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18",
  api: "M8 4c-2 0-3 1-3 3v2c0 2-1 3-2 3 1 0 2 1 2 3v2c0 2 1 3 3 3M16 4c2 0 3 1 3 3v2c0 2 1 3 2 3-1 0-2 1-2 3v2c0 2-1 3-3 3M9 12h.01M12 12h.01M15 12h.01",
  mobile: "M7 3h10v18H7zM11 18h2",
  server: "M4 4h16v7H4zM4 13h16v7H4zM7.5 7.5h.01M7.5 16.5h.01",
  ai: "M11 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 16v5M16.5 18.5h5",
  package: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9M8 5.3l8 4.5",
  code: "M8 7l-5 5 5 5M16 7l5 5-5 5M14 5l-4 14",
  live: "M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2zM8.5 15.5a5 5 0 0 1 0-7M15.500 8.5a5 5 0 0 1 0 7M5.500 18.5a9 9 0 0 1 0-13M18.500 5.5a9 9 0 0 1 0 13",
  tag: "M3 3h8l10 10-8 8L3 11zM7.5 7.5h.01",
  grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM17 13.500a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7z",
  assets: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9",
  activity: "M3 12h4l3-7 4 14 3-7h4",
  reports: "M6 3h8l5 5v13H6zM14 3v5h5M9 13h7M9 17h7",
  overview: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  members: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14.5a6.5 6.5 0 0 1 3.5 5.5",
  plan: "M3 6h18v12H3zM3 10h18M7 14.5h4",
  integrations: "M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4",
  sweeps: "M20 12a8 8 0 1 1-3-6.2M20 4v5h-5M12 12l4-2",
  findings: "M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6zM12 8v5M12 16v.5",
  fixes: "M6 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM6 8v8M6 21a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM18 16V9a3 3 0 0 0-3-3h-3M18 21a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  assistant: "M4 5h16v11H9l-5 4zM9 10.5h.01M12 10.5h.01M15 10.5h.01",
  scopes: "M3 7l9-4 9 4-9 4zM3 12l9 4 9-4M3 17l9 4 9-4",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4",
  bell: "M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15zM10 21h4",
  settings: "M4 7h10M18 7h2M14 7a2 2 0 1 0 4 0 2 2 0 0 0-4 0zM4 17h2M10 17h10M6 17a2 2 0 1 0 4 0 2 2 0 0 0-4 0z",
  preferences: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 3v18M12 8h6.5M12 12h9M12 16h6.5",
  help: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9.500a2.500 2.500 0 1 1 3.500 2.300c-.700.300-1 .900-1 1.700M12 17v.01",
  plus: "M12 5v14M5 12h14",
  chevrons: "M8 9l4-4 4 4M8 15l4 4 4-4",
  profile: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
};

export function NavIcon({ name }: { name: AnyIcon }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      width="1.125em"
      height="1.125em"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}

/** An icon in a soft square, to mark a section or a choice. Decoration only. */
export function IconTile({ name, isActive }: { name: AnyIcon; isActive?: boolean }) {
  return (
    <span
      className={`flex size-10 shrink-0 items-center justify-center rounded-lg text-xl ${isActive ? "bg-accent text-on-accent" : "bg-accent-muted text-primary"}`}
    >
      <NavIcon name={name} />
    </span>
  );
}
