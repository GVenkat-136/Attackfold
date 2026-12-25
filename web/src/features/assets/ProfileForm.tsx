import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Selector } from "@astryxdesign/core/Selector";
import { TextArea } from "@astryxdesign/core/TextArea";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState, type FormEvent } from "react";

import type { AssetDetail, AssetProfile, Category } from "../../types/api";
import { request } from "../api/client";
import { CATEGORY_NAMES } from "./targetOptions";

type Props = { asset: AssetDetail; onSaved: () => Promise<void>; onCancel: () => void };

export function ProfileForm({ asset, onSaved, onCancel }: Props) {
  const [profile, setProfile] = useState<AssetProfile>({
    name: asset.name,
    description: asset.description,
    category: asset.category,
  });
  const [error, setError] = useState<string | null>(null);
  const set = (changes: Partial<AssetProfile>) => setProfile((current) => ({ ...current, ...changes }));

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!profile.name.trim()) return setError("Enter a name.");
    const result = await request(`/api/v1/assets/${asset.id}/profile`, "PATCH", profile);
    if (!result.ok) return setError(result.message);
    await onSaved();
  }

  return (
    <form onSubmit={(event) => void save(event)} className="flex w-full max-w-lg flex-col gap-4">
      <TextInput label="Asset Name" value={profile.name} onChange={(name) => set({ name })} />
      <TextArea
        label="Description"
        isOptional
        rows={3}
        width="100%"
        htmlMaxLength={1000}
        value={profile.description}
        onChange={(description) => set({ description })}
      />
      <Selector
        label="Category"
        options={Object.entries(CATEGORY_NAMES).map(([value, label]) => ({ value, label }))}
        value={profile.category}
        onChange={(category) => set({ category: category as Category })}
      />
      {error && <Banner status="error" role="alert" title={error} />}
      <div className="flex gap-3">
        <Button type="submit" label="Save Asset" variant="primary" />
        <Button label="Cancel" onClick={onCancel} />
      </div>
    </form>
  );
}
