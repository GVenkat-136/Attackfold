import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import type { AssetDetail, TargetDetail, TargetRequest, TargetType } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { SCANNABLE } from "../sweeps/labels";
import { SweepPanel } from "../sweeps/SweepPanel";
import { placeText, PLATFORM_OPTIONS, SCAN_NAMES } from "./assetOptions";
import { ProofPanel } from "./ProofPanel";
import { TargetForm } from "./TargetForm";
import { emptyTarget, KIND_OF_TYPE, targetProblem, TYPE_NAMES } from "./targetOptions";

type Props = { asset: AssetDetail; onChange: () => Promise<void>; onSweepEnd: () => void };

/** An Asset's targets: what can be assessed, and the Sweeps of each repository. */
export function TargetSection({ asset, onChange, onSweepEnd }: Props) {
  const categories = useResource<{ category: string; target_types: TargetType[] }[]>("/api/v1/asset-categories");
  const allowed = categories.result?.ok
    ? (categories.result.data.find((item) => item.category === asset.category)?.target_types ?? [])
    : [];
  const [draft, setDraft] = useState<{ id: string | null; target: TargetRequest } | null>(null);
  const [removing, setRemoving] = useState<TargetDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [repositoryId, setRepositoryId] = useState<string | null>(null);

  const repositories = asset.targets.filter((target) => target.type === "repository");
  const repository = repositories.find((item) => item.id === repositoryId) ?? repositories[0];
  const canScan = repository?.scan_types.some((type) => SCANNABLE.includes(type));

  async function save() {
    if (!draft) return;
    const problem = targetProblem(draft.target);
    if (problem) return setError(problem);
    const result = draft.id
      ? await request(`/api/v1/targets/${draft.id}`, "PATCH", draft.target)
      : await request(`/api/v1/assets/${asset.id}/targets`, "POST", draft.target);
    if (!result.ok) return setError(result.message);
    setDraft(null);
    setError(null);
    await onChange();
  }

  async function remove() {
    const result = await request(`/api/v1/targets/${removing!.id}`, "DELETE");
    setRemoving(null);
    setError(result.ok ? null : result.message);
    await onChange();
  }

  const open = (id: string | null, target: TargetRequest) => {
    setError(null);
    setDraft({ id, target });
  };

  return (
    <>
      <section aria-labelledby="targets-heading" className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Heading level={2} id="targets-heading">
            Targets
          </Heading>
          {asset.can_manage && !draft && allowed.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {allowed.map((type) => (
                <Button key={type} label={`Add ${TYPE_NAMES[type]}`} size="sm" onClick={() => open(null, emptyTarget(type))} />
              ))}
            </div>
          )}
        </div>
        {error && <Banner status="error" role="alert" title={error} />}
        {draft && (
          <form
            className="flex w-full max-w-lg flex-col gap-4"
            onSubmit={(event) => {
              event.preventDefault();
              void save();
            }}
          >
            <Heading level={3}>
              {draft.id ? "Edit" : "Add"} {TYPE_NAMES[draft.target.type]}
            </Heading>
            <TargetForm
              scopeId={asset.scope_id}
              category={asset.category}
              value={draft.target}
              onChange={(target) => setDraft({ id: draft.id, target })}
            />
            <div className="flex gap-3">
              <Button type="submit" label="Save Target" variant="primary" />
              <Button label="Cancel" onClick={() => { setDraft(null); setError(null); }} />
            </div>
          </form>
        )}
        {asset.targets.length === 0 && !draft && (
          <Text as="p">Not set up. Add a target before anything can be assessed.</Text>
        )}
        <ul className="flex flex-col">
          {asset.targets.map((target) => (
            <li key={target.id} className="flex flex-col gap-2 border-t border-border py-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex min-w-0 flex-col gap-1">
                  <Text weight="semibold">
                    {TYPE_NAMES[target.type]}
                    {target.component && `, ${target.component}`}
                  </Text>
                  <Text wordBreak="break-all">{target.address}</Text>
                  <Text type="supporting" color="secondary">
                    {PLATFORM_OPTIONS[KIND_OF_TYPE[target.type]]?.find((o) => o.value === target.platform)?.label}{" "}
                    {placeText(target) && `${placeText(target)}. `}
                    {target.branch && `Branch: ${target.branch}. `}
                    Scan types: {target.scan_types.map((type) => SCAN_NAMES[type]).join(", ")}.
                    {target.verify_secrets && " Live secret checks are on."}
                    {target.type !== "repository" && " Scanning is not available yet."}
                  </Text>
                </div>
                {asset.can_manage && !draft && (
                  <div className="flex gap-2">
                    <Button label="Edit Target" size="sm" onClick={() => open(target.id, { ...target })} />
                    <Button label="Remove Target" size="sm" variant="ghost" onClick={() => setRemoving(target)} />
                  </div>
                )}
              </div>
              {target.proof && (
                <ProofPanel targetId={target.id} proof={target.proof} canManage={asset.can_manage} onChange={onChange} />
              )}
            </li>
          ))}
        </ul>
      </section>
      {asset.targets.some((target) => target.type !== "repository") && (
        <Banner
          status="info"
          title="Live targets cannot be scanned yet"
          description="Nothing has been scanned on them. No findings does not mean they are safe."
        />
      )}
      {repository && canScan && (
        <div className="flex flex-col gap-3">
          {repositories.length > 1 && (
            <div className="w-full max-w-lg">
              <Selector
                label="Repository"
                options={repositories.map((item) => ({
                  value: item.id,
                  label: [item.address, item.branch, placeText(item)].filter(Boolean).join(", "),
                }))}
                value={repository.id}
                onChange={(id) => setRepositoryId(id)}
              />
            </div>
          )}
          <SweepPanel
            key={repository.id}
            assetId={asset.id}
            targetId={repository.id}
            branch={repository.branch}
            canRun={asset.can_manage}
            onSweepEnd={onSweepEnd}
          />
        </div>
      )}
      <AlertDialog
        isOpen={removing !== null}
        onOpenChange={(isOpen) => !isOpen && setRemoving(null)}
        title="Remove Target?"
        description={`${removing?.address} will be removed from this Asset.`}
        actionLabel="Remove Target"
        onAction={() => void remove()}
      />
    </>
  );
}
