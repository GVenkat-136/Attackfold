import { Button } from "@astryxdesign/core/Button";
import { MultiSelector } from "@astryxdesign/core/MultiSelector";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import type { Versions } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { usePolling } from "./usePolling";

// Git refuses ":" in names, so this can never be a real branch.
export const DEFAULT_BRANCH = ":default";

type Props = { assetId: string; targetId: string; branch: string | null; value: string[]; onChange: (value: string[]) => void };

export function VersionPicker({ assetId, targetId, branch, value, onChange }: Props) {
  const path = `/api/v1/assets/${assetId}/versions?target_id=${targetId}`;
  const versions = useResource<Versions>(path);
  const [error, setError] = useState<string | null>(null);
  const data = versions.result?.ok ? versions.result.data : null;
  usePolling(data?.is_listing === true, versions.reload);

  async function load() {
    setError(null);
    const result = await request<Versions>(path, "POST");
    if (!result.ok) setError(result.message);
    await versions.reload();
  }

  const names = (list: string[]) => list.map((name) => ({ value: name, label: name }));
  const options = [
    // Asking for no name scans the target's branch.
    { value: DEFAULT_BRANCH, label: branch ?? "Default branch" },
    ...(data?.branches.length ? [{ type: "section" as const, title: "Branches", options: names(data.branches.filter((name) => name !== branch)) }] : []),
    ...(data?.tags.length ? [{ type: "section" as const, title: "Tags", options: names(data.tags.filter((tag) => !data.branches.includes(tag))) }] : []),
  ];
  const problem = error ?? data?.error;

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-end gap-3">
        <div className="w-full max-w-sm">
          <MultiSelector
            label="Versions to Scan"
            options={options}
            value={value}
            onChange={(next) => onChange(next)}
            triggerDisplay="labels"
            hasSearch
          />
        </div>
        <Button
          label={data?.listed_at ? "Reload Branches and Tags" : "Load Branches and Tags"}
          variant="secondary"
          isLoading={data?.is_listing}
          onClick={() => void load()}
        />
      </div>
      {problem && (
        <Text as="p" role="alert">
          {problem}
        </Text>
      )}
    </div>
  );
}
