import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { AssetFindings } from "../../features/assets/AssetFindings";
import { ProfileForm } from "../../features/assets/ProfileForm";
import { TargetSection } from "../../features/assets/TargetSection";
import { CATEGORY_NAMES } from "../../features/assets/targetOptions";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { AssetDetail } from "../../types/api";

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
            <Text color="secondary">{CATEGORY_NAMES[detail.category]}</Text>
            {detail.description && <Text wordBreak="break-word">{detail.description}</Text>}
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
        <ProfileForm
          asset={detail}
          onSaved={async () => {
            await asset.reload();
            setEditing(false);
          }}
          onCancel={() => setEditing(false)}
        />
      )}
      <TargetSection asset={detail} onChange={asset.reload} onSweepEnd={() => setSwept((count) => count + 1)} />
      {detail.targets.some((target) => target.type === "repository") && (
        <AssetFindings hubId={detail.hub_id} assetId={detail.id} version={swept} />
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
