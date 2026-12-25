import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { AssetFindings } from "../../features/assets/AssetFindings";
import { AssetForm } from "../../features/assets/AssetForm";
import { KIND_NAMES, placeText, PLATFORM_OPTIONS, SCAN_NAMES } from "../../features/assets/assetOptions";
import { ProofPanel } from "../../features/assets/ProofPanel";
import { SCANNABLE } from "../../features/sweeps/labels";
import { SweepPanel } from "../../features/sweeps/SweepPanel";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { AssetCreate, AssetDetail } from "../../types/api";

export function AssetPage() {
  const assetId = encodeURIComponent(useParams().assetId ?? "");
  const asset = useResource<AssetDetail>(`/api/v1/assets/${assetId}`);
  const navigate = useNavigate();
  const [isEditing, setEditing] = useState(false);
  const [isDeleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Goes up when a Sweep ends, so the findings below load again.
  const [swept, setSwept] = useState(0);

  useShowHub(asset.result?.ok ? asset.result.data.hub_id : null);
  const { me } = useWorkspace();

  if (!asset.result) return <Loading />;
  if (!asset.result.ok) return <LoadError {...asset.result} onRetry={() => void asset.reload()} />;
  const detail = asset.result.data;
  const platform = PLATFORM_OPTIONS[detail.kind]?.find((o) => o.value === detail.platform)?.label;

  async function save({ name, target, platform, scan_types, verify_secrets, environment, exposure }: AssetCreate) {
    const body = { name, target, platform, scan_types, verify_secrets, environment, exposure };
    const result = await request(`/api/v1/assets/${assetId}`, "PATCH", body);
    if (!result.ok) return result.message;
    await asset.reload();
    setEditing(false);
    return null;
  }

  async function remove() {
    const result = await request(`/api/v1/assets/${assetId}`, "DELETE");
    setDeleting(false);
    if (result.ok) void navigate(`/scopes/${detail.scope_id}`);
    else setError(result.message);
  }

  return (
    <>
      <PageHeader
        title={detail.name}
        crumbs={[
          {
            label: me.hubs.find((item) => item.id === detail.hub_id)?.name ?? "Hub",
            href: `/hubs/${detail.hub_id}`,
          },
          { label: detail.scope_name, href: `/scopes/${detail.scope_id}` },
          { label: detail.name },
        ]}
        meta={
          <>
            <Text color="secondary">
              {KIND_NAMES[detail.kind]}
              {platform && `, ${platform}`}
              {placeText(detail) && `. ${placeText(detail)}`}
            </Text>
            <Text wordBreak="break-all">{detail.target}</Text>
            <Text color="secondary">
              Scan types: {detail.scan_types.map((type) => SCAN_NAMES[type]).join(", ")}.
              {detail.verify_secrets && " Live secret checks are on."}
            </Text>
          </>
        }
        actions={
          detail.can_manage &&
          !isEditing && (
            <>
              <Button label="Edit Asset" size="sm" onClick={() => setEditing(true)} />
              <Button label="Delete Asset" size="sm" variant="ghost" onClick={() => setDeleting(true)} />
            </>
          )
        }
      />
      {error && <Banner status="error" role="alert" title={error} />}
      {isEditing && (
        <AssetForm initial={detail} action="Save Asset" onSave={save} onCancel={() => setEditing(false)} />
      )}
      {detail.kind !== "repository" && !isEditing && (
        <Banner
          status="info"
          title="Scanning is not available yet for this Asset"
          description="Nothing has been scanned. An empty result does not mean it is safe."
        />
      )}
      {detail.proof && !isEditing && (
        <ProofPanel assetId={detail.id} proof={detail.proof} canManage={detail.can_manage} onChange={asset.reload} />
      )}
      {detail.kind === "repository" && detail.scan_types.some((type) => SCANNABLE.includes(type)) && !isEditing && (
        <>
          <SweepPanel
            assetId={detail.id}
            canRun={detail.can_manage}
            onSweepEnd={() => setSwept((count) => count + 1)}
          />
          <AssetFindings hubId={detail.hub_id} assetId={detail.id} version={swept} />
        </>
      )}
      <AlertDialog
        isOpen={isDeleting}
        onOpenChange={setDeleting}
        title="Delete Asset?"
        description={`${detail.name}, its Sweeps and its findings will be removed. This cannot be undone.`}
        actionLabel="Delete Asset"
        onAction={() => void remove()}
      />
    </>
  );
}
