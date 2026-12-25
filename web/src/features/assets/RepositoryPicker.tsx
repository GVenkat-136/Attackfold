import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";

import type { RepositoryOption } from "../../types/api";
import { useResource } from "../api/useResource";

type Props = { scopeId: string; value: string; onPick: (url: string, name: string) => void };

/** The repositories this Hub connected. Typing an address still works. */
export function RepositoryPicker({ scopeId, value, onPick }: Props) {
  const options = useResource<RepositoryOption[]>(`/api/v1/scopes/${scopeId}/repositories`);
  if (!options.result?.ok) return null;
  const list = options.result.data;
  if (list.length === 0) {
    return (
      <Text type="supporting" color="secondary">
        For private repositories, a Hub Owner connects GitHub on the Integrations page.
      </Text>
    );
  }
  return (
    <Selector
      label="Connected Repository"
      placeholder="Choose from GitHub"
      hasSearch
      options={list.map((item) => ({
        value: item.url,
        label: item.private ? `${item.name} (private)` : item.name,
      }))}
      value={list.some((item) => item.url === value) ? value : undefined}
      onChange={(url) => {
        const found = list.find((item) => item.url === url);
        if (found) onPick(found.url, found.name.split("/").at(-1) ?? found.name);
      }}
    />
  );
}
