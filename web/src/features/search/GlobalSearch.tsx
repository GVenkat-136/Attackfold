import { Text } from "@astryxdesign/core/Text";
import { Typeahead } from "@astryxdesign/core/Typeahead";
import { useMemo } from "react";
import { useNavigate } from "react-router";

import type { AssetSummary } from "../../types/api";
import { request } from "../api/client";
import { useWorkspace } from "../shell/workspace";
import { buildEntries, matching, type SearchEntry } from "./searchItems";

export function GlobalSearch() {
  const { me, hub, scopes } = useWorkspace();
  const navigate = useNavigate();

  const source = useMemo(() => {
    // Assets are fetched on the first search, then kept until the Scopes change.
    let assets: Promise<AssetSummary[]> | null = null;
    const loadAssets = async () => {
      const results = await Promise.all(
        scopes.map((scope) => request<AssetSummary[]>(`/api/v1/scopes/${scope.id}/assets`)),
      );
      return results.flatMap((result) => (result.ok ? result.data : []));
    };
    return {
      bootstrap: () => [],
      search: async (query: string) => {
        assets ??= loadAssets();
        return matching(buildEntries(hub, me.hubs, scopes, await assets), query);
      },
    };
  }, [hub, me.hubs, scopes]);

  return (
    <Typeahead<SearchEntry>
      label="Search"
      isLabelHidden
      placeholder="Search this Hub"
      searchSource={source}
      value={null}
      onChange={(item) => item && void navigate(item.auxiliaryData.href)}
      renderItem={(item) => (
        <span className="flex w-full items-center justify-between gap-3">
          <Text maxLines={1}>{item.label}</Text>
          <Text type="supporting" color="secondary">
            {item.auxiliaryData.kind}
          </Text>
        </span>
      )}
    />
  );
}
