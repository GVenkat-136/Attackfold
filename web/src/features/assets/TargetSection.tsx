import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Dialog } from "@astryxdesign/core/Dialog";
import { DropdownMenu } from "@astryxdesign/core/DropdownMenu";
import { Heading } from "@astryxdesign/core/Heading";
import { IconButton } from "@astryxdesign/core/IconButton";
import { Text } from "@astryxdesign/core/Text";
import { Pencil, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { useState } from "react";
import { createPortal } from "react-dom";

import type { AssetDetail, TargetDetail, TargetRequest, TargetType } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { IconTile } from "../shell/icons";
import {
  ENVIRONMENT_NAMES,
  EXPOSURE_NAMES,
  PLATFORM_OPTIONS,
  PROOF_NAMES,
  SCAN_NAMES,
} from "./assetOptions";
import { ProofPanel } from "./ProofPanel";
import { TargetForm } from "./TargetForm";
import { emptyTarget, KIND_OF_TYPE, targetProblem, TYPE_ICONS, TYPE_NAMES } from "./targetOptions";

// The header and every row share these, so the columns line up.
const COLUMNS =
  "lg:grid lg:grid-cols-[minmax(0,2.2fr)_minmax(0,1fr)_minmax(0,1.5fr)_7.5rem] lg:items-center lg:gap-4";

type Props = {
  asset: AssetDetail;
  onChange: () => Promise<void>;
  /** Where in the page header the Add button goes. */
  slot: HTMLElement | null;
};

/** An Asset's targets: what can be assessed. */
export function TargetSection({ asset, onChange, slot }: Props) {
  const categories = useResource<{ category: string; target_types: TargetType[] }[]>("/api/v1/asset-categories");
  const allowed = categories.result?.ok
    ? (categories.result.data.find((item) => item.category === asset.category)?.target_types ?? [])
    : [];
  const [draft, setDraft] = useState<{ id: string | null; target: TargetRequest } | null>(null);
  const [removing, setRemoving] = useState<TargetDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The target whose ownership steps are open.
  const [proving, setProving] = useState<string | null>(null);

  async function save() {
    if (!draft) return;
    const problem = targetProblem(draft.target);
    if (problem) return setError(problem);
    const result = draft.id
      ? await request(`/api/v1/targets/${draft.id}`, "PATCH", draft.target)
      : await request(`/api/v1/assets/${asset.id}/targets`, "POST", draft.target);
    if (!result.ok) return setError(result.message);
    close();
    await onChange();
  }

  async function remove() {
    const result = await request(`/api/v1/targets/${removing!.id}`, "DELETE");
    setRemoving(null);
    setError(result.ok ? null : result.message);
    await onChange();
  }

  const close = () => {
    setDraft(null);
    setError(null);
  };

  const open = (id: string | null, target: TargetRequest) => {
    setError(null);
    setDraft({ id, target });
  };

  return (
    <section aria-label="Targets" className="flex flex-col gap-4">
      {error && !draft && <Banner status="error" role="alert" title={error} />}
      {asset.targets.length === 0 ? (
        <Text as="p">Not set up. Add a target before anything can be assessed.</Text>
      ) : (
        <div className="flex flex-col">
          <div aria-hidden="true" className={`hidden border-b border-border px-3 pb-2 ${COLUMNS}`}>
            {["Target", "Details", "Scan Types"].map((heading) => (
              <Text key={heading} type="supporting" color="secondary" weight="semibold">
                {heading}
              </Text>
            ))}
          </div>
          <ul className="flex flex-col">
            {asset.targets.map((target) => {
              const platform = PLATFORM_OPTIONS[KIND_OF_TYPE[target.type]]?.find(
                (option) => option.value === target.platform,
              )?.label;
              const details = [
                platform,
                target.type === "repository" && `Branch: ${target.branch ?? "default"}`,
                target.environment && ENVIRONMENT_NAMES[target.environment],
                target.exposure && EXPOSURE_NAMES[target.exposure],
              ].filter(Boolean);
              const { proof } = target;
              // Open while a check runs, so its answer is fetched and seen.
              const isProving = proof && (proving === target.id || proof.status === "checking");
              return (
                <li key={target.id} className="flex flex-col gap-3 border-b border-border px-3 py-4">
                  <div className={`flex flex-col gap-3 ${COLUMNS}`}>
                    <div className="flex min-w-0 items-center gap-3">
                      <IconTile name={TYPE_ICONS[target.type]} />
                      <div className="flex min-w-0 flex-col">
                        <Text weight="semibold">
                          {TYPE_NAMES[target.type]}
                          {target.component && `, ${target.component}`}
                        </Text>
                        <Text type="supporting" color="secondary" wordBreak="break-all">
                          {target.address}
                        </Text>
                      </div>
                    </div>
                    <div className="flex flex-col">
                      <Text>{details.join(", ") || "Not set"}</Text>
                      {proof && (
                        <Text type="supporting" color="secondary">
                          Ownership: {PROOF_NAMES[proof.status]}
                        </Text>
                      )}
                    </div>
                    <div className="flex flex-col">
                      <Text>{target.scan_types.map((type) => SCAN_NAMES[type]).join(", ")}</Text>
                      {target.type !== "repository" && (
                        <Text type="supporting" color="secondary">
                          Scanning is not available yet.
                        </Text>
                      )}
                      {target.verify_secrets && (
                        <Text type="supporting" color="secondary">
                          Live secret checks are on.
                        </Text>
                      )}
                    </div>
                    <div className="flex gap-1 lg:justify-end">
                      {proof && (
                        <IconButton
                          label={`${isProving ? "Hide" : "Show"} ownership steps for ${target.address}`}
                          tooltip="Ownership"
                          variant={isProving ? "secondary" : "ghost"}
                          icon={<ShieldCheck aria-hidden="true" size={18} />}
                          onClick={() => setProving(isProving ? null : target.id)}
                        />
                      )}
                      {asset.can_manage && (
                        <>
                          <IconButton
                            label={`Edit ${target.address}`}
                            tooltip="Edit Target"
                            variant="ghost"
                            icon={<Pencil aria-hidden="true" size={18} />}
                            onClick={() => open(target.id, { ...target })}
                          />
                          <IconButton
                            label={`Remove ${target.address}`}
                            tooltip="Remove Target"
                            variant="ghost"
                            icon={<Trash2 aria-hidden="true" size={18} />}
                            onClick={() => setRemoving(target)}
                          />
                        </>
                      )}
                    </div>
                  </div>
                  {isProving && (
                    <ProofPanel targetId={target.id} proof={proof} canManage={asset.can_manage} onChange={onChange} />
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}
      {slot &&
        asset.can_manage &&
        allowed.length > 0 &&
        createPortal(
          <DropdownMenu
            alignment="end"
            button={{ label: "Add Target", variant: "primary", icon: <Plus aria-hidden="true" size={18} /> }}
            items={allowed.map((type) => ({
              label: TYPE_NAMES[type],
              onClick: () => open(null, emptyTarget(type)),
            }))}
          />,
          slot,
        )}
      <Dialog
        isOpen={draft !== null}
        onOpenChange={(isOpen) => !isOpen && close()}
        purpose="form"
        width="min(60rem, 94vw)"
        maxHeight="90dvh"
        padding={6}
      >
        {draft && (
          <form
            className="flex w-full flex-col gap-4"
            onSubmit={(event) => {
              event.preventDefault();
              void save();
            }}
          >
            <Heading level={2}>
              {draft.id ? "Edit" : "Add"} {TYPE_NAMES[draft.target.type]}
            </Heading>
            {error && <Banner status="error" role="alert" title={error} />}
            <TargetForm
              scopeId={asset.scope_id}
              category={asset.category}
              value={draft.target}
              onChange={(target) => setDraft({ id: draft.id, target })}
            />
            <div className="flex justify-end gap-3 border-t border-border pt-4">
              <Button label="Cancel" onClick={close} />
              <Button type="submit" label="Save Target" variant="primary" />
            </div>
          </form>
        )}
      </Dialog>
      <AlertDialog
        isOpen={removing !== null}
        onOpenChange={(isOpen) => !isOpen && setRemoving(null)}
        title="Remove Target?"
        description={`${removing?.address} will be removed from this Asset.`}
        actionLabel="Remove Target"
        onAction={() => void remove()}
      />
    </section>
  );
}
