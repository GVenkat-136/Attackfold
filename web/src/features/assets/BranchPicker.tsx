import { Button } from "@astryxdesign/core/Button";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState } from "react";

import type { Branches } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { usePolling } from "../sweeps/usePolling";

// Git refuses ":" in names, so this can never be a real branch.
const DEFAULT = ":default";

type Props = {
  scopeId: string;
  url: string;
  value: string | null;
  onChange: (branch: string | null) => void;
};

/** The branch a repository target is scanned on. The list is read from its host. */
export function BranchPicker({ scopeId, url, value, onChange }: Props) {
  // Read only when asked, not while the address is still being typed.
  const [asked, setAsked] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const path = `/api/v1/scopes/${scopeId}/branches`;
  const address = url.trim();
  const lookup = useResource<Branches>(asked === address ? `${path}?url=${encodeURIComponent(asked)}` : null);
  const data = lookup.result?.ok ? lookup.result.data : null;
  usePolling(data?.is_listing === true, lookup.reload);

  async function load() {
    setError(null);
    const result = await request<Branches>(path, "POST", { url: address });
    // Only an address the server accepted goes into the status request's address,
    // which may be logged. A pasted token is refused above.
    if (!result.ok) return setError(result.message);
    setAsked(address);
    if (asked === address) await lookup.reload();
  }

  // A branch already chosen stays in the list, loaded or not.
  const names = [...new Set([...(value ? [value] : []), ...(data?.branches ?? [])])];
  const problem = error ?? data?.error;

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1">
          <Selector
            label="Branch"
            description="Sweeps scan this branch unless you pick another."
            hasSearch
            options={[
              { value: DEFAULT, label: "Default branch" },
              ...names.map((name) => ({ value: name, label: name })),
            ]}
            value={value ?? DEFAULT}
            onChange={(next) => onChange(next === DEFAULT ? null : next)}
          />
        </div>
        <Button
          label={data?.listed ? "Reload Branches" : "Load Branches"}
          isDisabled={!address}
          isLoading={data?.is_listing}
          onClick={() => void load()}
        />
      </div>
      {problem && (
        <>
          <Text as="p" role="alert">
            {problem}
          </Text>
          <TextInput
            label="Branch Name"
            isOptional
            description="Or type the name."
            value={value ?? ""}
            onChange={(name) => onChange(name.trim() || null)}
          />
        </>
      )}
    </div>
  );
}
