import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { CheckboxList, CheckboxListItem } from "@astryxdesign/core/CheckboxList";
import { Selector } from "@astryxdesign/core/Selector";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState, type FormEvent } from "react";

import { useResource } from "../api/useResource";
import type { AssetCreate, AssetKind, CategoryInfo, Environment, Exposure, ScanType } from "../../types/api";
import {
  ENVIRONMENT_NAMES,
  EXPOSURE_NAMES,
  KIND_NAMES,
  KIND_SCANS,
  PLATFORM_OPTIONS,
  SCAN_NAMES,
  TARGET_LABELS,
} from "./assetOptions";
import { availableScans } from "./capabilities";
import { RepositoryPicker } from "./RepositoryPicker";

type Props = {
  initial?: AssetCreate;
  action: string;
  /** Returns an error sentence, or null when saved. */
  onSave: (asset: AssetCreate) => Promise<string | null>;
  onCancel: () => void;
  /** Given when adding, to offer the Hub's connected repositories. */
  scopeId?: string;
};

const EMPTY: AssetCreate = {
  name: "",
  kind: "repository",
  target: "",
  platform: null,
  scan_types: KIND_SCANS.repository,
  verify_secrets: false,
  environment: null,
  exposure: null,
};

export function AssetForm({ initial, action, onSave, onCancel, scopeId }: Props) {
  const [asset, setAsset] = useState<AssetCreate>(initial ?? EMPTY);
  const [isSaving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const platforms = PLATFORM_OPTIONS[asset.kind];
  const categories = useResource<CategoryInfo[]>("/api/v1/asset-categories");
  // Unknown until loaded, and nothing is claimed either way until then.
  const available = categories.result?.ok
    ? availableScans(categories.result.data, asset.kind)
    : null;
  const set = (changes: Partial<AssetCreate>) => setAsset((current) => ({ ...current, ...changes }));

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!asset.name.trim() || !asset.target.trim()) return setError("Fill in every field.");
    if (platforms && !asset.platform) return setError("Choose a platform or provider.");
    if (asset.scan_types.length === 0) return setError("Choose at least one scan type.");
    setSaving(true);
    setError(null);
    const problem = await onSave(asset);
    setSaving(false);
    setError(problem);
  }

  return (
    <form onSubmit={(event) => void save(event)} className="flex w-full max-w-md flex-col gap-4">
      {/* The kind decides how the target is checked, so it cannot change later. */}
      {!initial && (
        <Selector
          label="Kind"
          options={Object.entries(KIND_NAMES).map(([value, label]) => ({ value, label }))}
          value={asset.kind}
          onChange={(value) => {
            const kind = value as AssetKind;
            set({ kind, platform: null, scan_types: KIND_SCANS[kind] });
          }}
        />
      )}
      {scopeId && asset.kind === "repository" && (
        <RepositoryPicker
          scopeId={scopeId}
          value={asset.target}
          onPick={(target, name) => set({ target, name: asset.name.trim() ? asset.name : name })}
        />
      )}
      <TextInput label="Asset Name" value={asset.name} onChange={(name) => set({ name })} />
      {platforms && (
        <Selector
          label={asset.kind === "mobile_app" ? "Platform" : "Provider"}
          options={platforms}
          value={asset.platform ?? undefined}
          onChange={(platform) => set({ platform: platform ?? null })}
        />
      )}
      <TextInput
        label={TARGET_LABELS[asset.kind]}
        value={asset.target}
        onChange={(target) => set({ target })}
        description="Do not include passwords, tokens or keys."
      />
      {/* Branches and tags already tell a repository's versions apart. */}
      {asset.kind !== "repository" && (
        <>
          <Selector
            label="Environment"
            placeholder="Not set"
            hasClear
            options={Object.entries(ENVIRONMENT_NAMES).map(([value, label]) => ({ value, label }))}
            value={asset.environment ?? null}
            onChange={(value) => set({ environment: value as Environment | null })}
          />
          <Selector
            label="Exposure"
            description="Who can reach it."
            placeholder="Not set"
            hasClear
            options={Object.entries(EXPOSURE_NAMES).map(([value, label]) => ({ value, label }))}
            value={asset.exposure ?? null}
            onChange={(value) => set({ exposure: value as Exposure | null })}
          />
        </>
      )}
      <CheckboxList
        label="Scan Types"
        value={asset.scan_types}
        onChange={(values) => set({ scan_types: values as ScanType[] })}
      >
        {KIND_SCANS[asset.kind].map((type) => (
          <CheckboxListItem
            key={type}
            value={type}
            label={SCAN_NAMES[type]}
            description={available && !available.includes(type) ? "Not available yet" : undefined}
          />
        ))}
      </CheckboxList>
      {asset.scan_types.includes("secrets") && (
        <CheckboxList
          label="Live Secret Checks"
          description="Signs in to the provider with each found secret to see whether it still works. The provider may log it."
          value={asset.verify_secrets ? ["verify"] : []}
          onChange={(values) => set({ verify_secrets: values.length > 0 })}
        >
          <CheckboxListItem value="verify" label="Check Whether Found Secrets Still Work" />
        </CheckboxList>
      )}
      {error && <Banner status="error" role="alert" title={error} />}
      <div className="flex gap-3">
        <Button type="submit" label={action} variant="primary" isLoading={isSaving} />
        <Button label="Cancel" onClick={onCancel} />
      </div>
    </form>
  );
}
