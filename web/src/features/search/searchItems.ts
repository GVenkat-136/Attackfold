import type { AssetSummary, HubSummary, ScopeSummary } from "../../types/api";
import { ACCOUNT, hubHref, IN_PROGRESS, LINKED, MANAGE, visibleTo, WORKSPACE } from "../shell/navigation.ts";

export type SearchEntry = {
  id: string;
  label: string;
  auxiliaryData: { href: string; kind: string };
};

const entry = (kind: string, label: string, href: string): SearchEntry => ({
  id: `${kind}:${href}`,
  label,
  auxiliaryData: { href, kind },
});

/** Everything that can be found, built only from what the server let this person see. */
export function buildEntries(
  hub: HubSummary | undefined,
  hubs: HubSummary[],
  scopes: ScopeSummary[],
  assets: AssetSummary[],
): SearchEntry[] {
  const pages = hub
    ? [
        ...visibleTo([...WORKSPACE, ...MANAGE, ...LINKED], hub.role).map((p) => entry("Page", p.label, hubHref(hub.id, p.path))),
        ...visibleTo(IN_PROGRESS, hub.role).map((p) =>
          entry("Coming Soon", p.label, hubHref(hub.id, p.path)),
        ),
      ]
    : [];
  return [
    ...scopes.map((scope) => entry("Scope", scope.name, `/scopes/${scope.id}`)),
    ...assets.map((asset) => entry("Asset", asset.name, `/assets/${asset.id}`)),
    ...hubs.map((item) => entry("Hub", item.name, hubHref(item.id, ""))),
    ...pages,
    ...ACCOUNT.map((page) => entry("Account", page.label, page.path)),
  ];
}

export function matching(entries: SearchEntry[], query: string): SearchEntry[] {
  const wanted = query.trim().toLowerCase();
  return entries.filter((item) => item.label.toLowerCase().includes(wanted)).slice(0, 8);
}
