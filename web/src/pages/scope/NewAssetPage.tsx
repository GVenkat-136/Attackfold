import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { SelectableCard } from "@astryxdesign/core/SelectableCard";
import { SelectableCardGroup } from "@astryxdesign/core/SelectableCardGroup";
import { Text } from "@astryxdesign/core/Text";
import { TextArea } from "@astryxdesign/core/TextArea";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { SCAN_NAMES } from "../../features/assets/assetOptions";
import { TargetForm } from "../../features/assets/TargetForm";
import {
  CATEGORY_HELP,
  CATEGORY_NAMES,
  emptyTarget,
  targetProblem,
  TYPE_NAMES,
} from "../../features/assets/targetOptions";
import { ChoiceCards } from "../../features/scopes/ChoiceCards";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { AssetDetail, Category, NewAsset, ScopeDetail, TargetRequest, TargetType } from "../../types/api";

const STEPS = ["Category", "Details", "Targets", "Review"];
const LIVE_TYPE: Partial<Record<Category, TargetType>> = {
  web_application: "web",
  api: "api",
  mobile_application: "mobile_build",
  infrastructure: "cloud_account",
  ai_application: "ai_endpoint",
};
type Approach = "source" | "live";

export function NewAssetPage() {
  const scopeId = encodeURIComponent(useParams().scopeId ?? "");
  const scope = useResource<ScopeDetail>(`/api/v1/scopes/${scopeId}`);
  const navigate = useNavigate();
  const { me } = useWorkspace();
  const [step, setStep] = useState(0);
  const [category, setCategory] = useState<Category | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [approaches, setApproaches] = useState<Approach[]>([]);
  const [targets, setTargets] = useState<Partial<Record<Approach, TargetRequest>>>({});
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setSaving] = useState(false);
  useShowHub(scope.result?.ok ? scope.result.data.hub_id : null);

  if (!scope.result) return <Loading />;
  if (!scope.result.ok) return <LoadError {...scope.result} onRetry={() => void scope.reload()} />;
  const detail = scope.result.data;
  const home = `/scopes/${detail.id}`;
  const liveType = category ? LIVE_TYPE[category] : undefined;
  const chosen = approaches.flatMap((approach) => {
    const target = targets[approach];
    return target && target.address.trim() ? [target] : [];
  });

  function pickCategory(next: Category | null) {
    setCategory(next);
    // The fields depend on the category, so what was typed for another one goes.
    setApproaches(next === "code_project" ? ["source"] : []);
    setTargets(next === "code_project" ? { source: emptyTarget("repository") } : {});
  }

  function pickApproaches(next: Approach[]) {
    setApproaches(next);
    setTargets((current) => ({
      ...current,
      ...(next.includes("source") && !current.source && { source: emptyTarget("repository") }),
      ...(next.includes("live") && !current.live && liveType && { live: emptyTarget(liveType) }),
    }));
  }

  function forward() {
    let problem: string | null = null;
    if (step === 0 && !category) problem = "Choose a category.";
    if (step === 1 && !name.trim()) problem = "Enter a name.";
    // A target left without an address is added later.
    if (step === 2) problem = chosen.map(targetProblem).find(Boolean) ?? null;
    setError(problem);
    if (!problem) setStep(step + 1);
  }

  async function create() {
    setSaving(true);
    setError(null);
    const body: NewAsset = { category: category!, name: name.trim(), description, targets: chosen };
    const result = await request<AssetDetail>(`/api/v1/scopes/${detail.id}/assets/setup`, "POST", body);
    setSaving(false);
    if (result.ok) void navigate(`/assets/${result.data.id}`);
    else setError(result.message);
  }

  const hubName = me.hubs.find((hub) => hub.id === detail.hub_id)?.name ?? "Hub";
  return (
    <>
      <PageHeader
        title="Add Asset"
        crumbs={[
          { label: hubName, href: `/hubs/${detail.hub_id}` },
          { label: detail.name, href: home },
          { label: "Add Asset" },
        ]}
        meta={<Text color="secondary">An Asset is one system. Nothing is scanned until you run a Sweep.</Text>}
      />
      {!detail.can_manage_assets ? (
        <Text as="p">Only an Owner or Operator of this Scope can add Assets.</Text>
      ) : (
        <div className="flex flex-col gap-5">
          <ol aria-label="Steps" className="flex flex-wrap gap-x-6 gap-y-1">
            {STEPS.map((label, at) => (
              <li key={label} aria-current={at === step ? "step" : undefined}>
                <Text weight={at === step ? "semibold" : "normal"} color={at === step ? "accent" : "secondary"}>
                  {at + 1}. {label}
                </Text>
              </li>
            ))}
          </ol>

          {step === 0 && (
            <ChoiceCards
              label="Category"
              names={CATEGORY_NAMES}
              help={CATEGORY_HELP}
              value={category}
              onChange={pickCategory}
            />
          )}

          {step === 1 && (
            <div className="flex w-full max-w-lg flex-col gap-4">
              <TextInput label="Asset Name" value={name} onChange={setName} hasAutoFocus />
              <TextArea
                label="Description"
                isOptional
                rows={3}
                width="100%"
                htmlMaxLength={1000}
                description="Do not include passwords, tokens or keys."
                value={description}
                onChange={setDescription}
              />
            </div>
          )}

          {step === 2 && (
            <div className="flex flex-col gap-6">
              {liveType && (
                <SelectableCardGroup
                  label="What to Assess"
                  description="Choose one, both, or neither and add targets later."
                  type="multiple"
                  value={approaches}
                  onChange={(value: string[]) => pickApproaches(value as Approach[])}
                  controlClassName="!grid gap-3 sm:grid-cols-2"
                >
                  {(
                    [
                      ["source", "Source Code", "Reads your repository."],
                      ["live", "Deployed or Live", "Tests the running system."],
                    ] as const
                  ).map(([key, title, help]) => (
                    <SelectableCard key={key} value={key} label={title} padding={3} renderIndicator={() => null}>
                      <span className="flex flex-col">
                        <Text weight="semibold">{title}</Text>
                        <Text type="supporting" color="secondary">
                          {help}
                        </Text>
                      </span>
                    </SelectableCard>
                  ))}
                </SelectableCardGroup>
              )}
              <div className="grid gap-x-10 gap-y-8 lg:grid-cols-2">
                {approaches.map((approach) => {
                  const target = targets[approach];
                  return (
                    target && (
                      <section key={approach} className="flex min-w-0 flex-col gap-4 border-t border-border pt-4">
                        <Heading level={2}>{approach === "source" ? "Source Code" : "Deployed or Live"}</Heading>
                        <TargetForm
                          scopeId={detail.id}
                          category={category!}
                          value={target}
                          onChange={(next) => setTargets((current) => ({ ...current, [approach]: next }))}
                        />
                      </section>
                    )
                  );
                })}
              </div>
              <Text type="supporting" color="secondary">
                Leave an address empty to add it later. More targets can be added on the Asset page.
              </Text>
            </div>
          )}

          {step === 3 && (
            <dl className="flex flex-col gap-3">
              <Fact term="Category" value={CATEGORY_NAMES[category!]} />
              <Fact term="Name" value={name.trim()} />
              {description.trim() && <Fact term="Description" value={description.trim()} />}
              {chosen.length === 0 && <Fact term="Targets" value="None yet. The Asset will show as not set up." />}
              {chosen.map((target) => (
                <Fact
                  key={target.type}
                  term={TYPE_NAMES[target.type]}
                  value={`${target.address}. ${target.scan_types.map((type) => SCAN_NAMES[type]).join(", ")}.`}
                />
              ))}
            </dl>
          )}

          {error && <Banner status="error" role="alert" title={error} />}
          <div className="flex justify-end gap-3 border-t border-border pt-4">
            <Button label="Cancel" variant="ghost" onClick={() => void navigate(home)} />
            {step > 0 && <Button label="Back" onClick={() => { setError(null); setStep(step - 1); }} />}
            {step < 3 ? (
              <Button label="Continue" variant="primary" onClick={forward} />
            ) : (
              <Button label="Create Asset" variant="primary" isLoading={isSaving} onClick={() => void create()} />
            )}
          </div>
        </div>
      )}
    </>
  );
}

function Fact({ term, value }: { term: string; value: string }) {
  return (
    <div className="flex flex-wrap gap-x-3">
      <dt className="w-32 shrink-0">
        <Text color="secondary">{term}</Text>
      </dt>
      <dd className="min-w-0 flex-1">
        <Text wordBreak="break-word">{value}</Text>
      </dd>
    </div>
  );
}
