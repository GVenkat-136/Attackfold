import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Text } from "@astryxdesign/core/Text";
import { TextArea } from "@astryxdesign/core/TextArea";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { TargetForm } from "../../features/assets/TargetForm";
import {
  CATEGORY_HELP,
  CATEGORY_ICONS,
  CATEGORY_NAMES,
  emptyTarget,
  targetProblem,
} from "../../features/assets/targetOptions";
import { ChoiceCards } from "../../features/scopes/ChoiceCards";
import { FormSection } from "../../features/scopes/FormSection";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { AssetDetail, Category, NewAsset, ScopeDetail, TargetRequest, TargetType } from "../../types/api";

const LIVE_TYPE: Partial<Record<Category, TargetType>> = {
  web_application: "web",
  api: "api",
  mobile_application: "mobile_build",
  infrastructure: "cloud_account",
  ai_application: "ai_endpoint",
};

export function NewAssetPage() {
  const scopeId = encodeURIComponent(useParams().scopeId ?? "");
  const scope = useResource<ScopeDetail>(`/api/v1/scopes/${scopeId}`);
  const navigate = useNavigate();
  const { me } = useWorkspace();
  const [category, setCategory] = useState<Category | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [source, setSource] = useState<TargetRequest>(() => emptyTarget("repository"));
  const [live, setLive] = useState<TargetRequest | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setSaving] = useState(false);
  useShowHub(scope.result?.ok ? scope.result.data.hub_id : null);

  if (!scope.result) return <Loading />;
  if (!scope.result.ok) return <LoadError {...scope.result} onRetry={() => void scope.reload()} />;
  const detail = scope.result.data;
  const home = `/scopes/${detail.id}`;

  function pickCategory(next: Category | null) {
    setCategory(next);
    // The scan types and live fields depend on the category.
    const liveType = next ? LIVE_TYPE[next] : undefined;
    setLive(liveType ? emptyTarget(liveType) : null);
    setSource((current) => ({ ...emptyTarget("repository"), address: current.address }));
  }

  async function create(event: FormEvent) {
    event.preventDefault();
    // A target left without an address is added later.
    const targets = [source, live].filter(
      (target): target is TargetRequest => !!target && target.address.trim() !== "",
    );
    const problem = !name.trim()
      ? "Enter a name."
      : !category
        ? "Choose a category."
        : (targets.map(targetProblem).find(Boolean) ?? null);
    if (problem) return setError(problem);
    setSaving(true);
    setError(null);
    const body: NewAsset = { category: category!, name: name.trim(), description, targets };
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
        <form onSubmit={(event) => void create(event)} className="flex w-full flex-col gap-4">
          <div className="grid gap-x-10 gap-y-8 lg:grid-cols-2">
            <FormSection
              icon="tag"
              title="About the Asset"
              description="The system you are testing. A name and a category are required."
            >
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
            </FormSection>
            <FormSection icon="grid" title="Type" description="What kind of system it is. It decides what can be tested.">
              <ChoiceCards
                label="Category"
                names={CATEGORY_NAMES}
                help={CATEGORY_HELP}
                icons={CATEGORY_ICONS}
                value={category}
                onChange={pickCategory}
              />
            </FormSection>
            {category && (
              <FormSection
                icon="code"
                title="Source Code"
                description="Reads your repository. Leave the address empty to add it later."
              >
                <TargetForm scopeId={detail.id} category={category} value={source} onChange={setSource} />
              </FormSection>
            )}
            {category && live && (
              <FormSection
                icon="live"
                title="Deployed or Live"
                description="Tests the running system. Leave the address empty to add it later."
              >
                <TargetForm scopeId={detail.id} category={category} value={live} onChange={setLive} />
              </FormSection>
            )}
          </div>
          {error && <Banner status="error" role="alert" title={error} />}
          <div className="flex justify-end gap-3 border-t border-border pt-4">
            <Button label="Cancel" onClick={() => void navigate(home)} />
            <Button type="submit" label="Create Asset" variant="primary" isLoading={isSaving} />
          </div>
        </form>
      )}
    </>
  );
}
