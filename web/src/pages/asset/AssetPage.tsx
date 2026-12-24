import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { AssetForm } from "../../features/assets/AssetForm";
import { KIND_NAMES, PLATFORM_OPTIONS, SCAN_NAMES } from "../../features/assets/assetOptions";
import { ProofPanel } from "../../features/assets/ProofPanel";
import { LoadError, Loading } from "../../features/shell/States";
import type { AssetCreate, AssetDetail } from "../../types/api";

export function AssetPage({ onHubKnown }: { onHubKnown: (hubId: string) => void }) {
  const assetId = encodeURIComponent(useParams().assetId ?? "");
  const asset = useResource<AssetDetail>(`/api/v1/assets/${assetId}`);
  const navigate = useNavigate();
  const [isEditing, setEditing] = useState(false);
  const [isDeleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hubId = asset.result?.ok ? asset.result.data.hub_id : null;
  useEffect(() => {
    if (hubId) onHubKnown(hubId);
  }, [hubId, onHubKnown]);

  if (!asset.result) return <Loading />;
  if (!asset.result.ok) return <LoadError {...asset.result} onRetry={() => void asset.reload()} />;
  const detail = asset.result.data;
  const platform = PLATFORM_OPTIONS[detail.kind]?.find((o) => o.value === detail.platform)?.label;

  async function save({ name, target, platform, scan_types }: AssetCreate) {
    const body = { name, target, platform, scan_types };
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
      <div className="flex flex-col gap-2">
        <div>
          <Link href={`/scopes/${detail.scope_id}`}>{detail.scope_name}</Link>
        </div>
        <Heading level={1}>{detail.name}</Heading>
        <Text color="secondary">
          {KIND_NAMES[detail.kind]}
          {platform && `, ${platform}`}
        </Text>
        <Text wordBreak="break-all">{detail.target}</Text>
        <Text color="secondary">
          Scan types: {detail.scan_types.map((type) => SCAN_NAMES[type]).join(", ")}.
        </Text>
        {detail.can_manage && !isEditing && (
          <div className="flex flex-wrap gap-3">
            <Button label="Edit Asset" size="sm" onClick={() => setEditing(true)} />
            <Button label="Delete Asset" size="sm" variant="ghost" onClick={() => setDeleting(true)} />
          </div>
        )}
      </div>
      {error && <Banner status="error" role="alert" title={error} />}
      {isEditing && (
        <AssetForm initial={detail} action="Save Asset" onSave={save} onCancel={() => setEditing(false)} />
      )}
      {detail.proof && !isEditing && (
        <ProofPanel assetId={detail.id} proof={detail.proof} canManage={detail.can_manage} onChange={asset.reload} />
      )}
      <AlertDialog
        isOpen={isDeleting}
        onOpenChange={setDeleting}
        title="Delete Asset?"
        description={`${detail.name} and its ownership proof will be removed. This cannot be undone.`}
        actionLabel="Delete Asset"
        onAction={() => void remove()}
      />
    </>
  );
}
