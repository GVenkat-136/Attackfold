import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useNavigate } from "react-router";

import type { AssetCreate, AssetDetail, AssetSummary } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { LoadError, Loading } from "../shell/States";
import { useOpenRequest } from "../shell/useOpenRequest";
import { AssetForm } from "./AssetForm";
import { KIND_NAMES, placeText, PROOF_NAMES } from "./assetOptions";

export function AssetList({ scopeId, canManage }: { scopeId: string; canManage: boolean }) {
  const path = `/api/v1/scopes/${scopeId}/assets`;
  const assets = useResource<AssetSummary[]>(path);
  const navigate = useNavigate();
  const [isAdding, setAdding] = useState(false);
  useOpenRequest("asset", () => setAdding(canManage));

  if (!assets.result) return <Loading />;
  if (!assets.result.ok) return <LoadError {...assets.result} onRetry={() => void assets.reload()} />;
  const list = assets.result.data;

  async function create(asset: AssetCreate) {
    const result = await request<AssetDetail>(path, "POST", asset);
    if (!result.ok) return result.message;
    void navigate(`/assets/${result.data.id}`);
    return null;
  }

  const addButton = <Button label="Add Asset" variant="primary" onClick={() => setAdding(true)} />;

  return (
    <section aria-labelledby="assets-heading" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Heading level={2} id="assets-heading">
          Assets
        </Heading>
        {canManage && list.length > 0 && !isAdding && addButton}
      </div>
      {isAdding && <AssetForm action="Add Asset" scopeId={scopeId} onSave={create} onCancel={() => setAdding(false)} />}
      {list.length === 0 && !isAdding && (
        <EmptyState
          title="No Assets Yet"
          description={
            canManage
              ? "An Asset is one thing to scan, such as a repository or a web app."
              : "An Owner or Operator of this Scope can add Assets."
          }
          actions={canManage ? addButton : undefined}
        />
      )}
      <ul className="flex flex-col">
        {list.map((asset) => (
          <li key={asset.id} className="flex flex-col gap-1 border-t border-border px-2 py-3 transition-colors hover:bg-accent-muted">
            <div className="flex flex-wrap justify-between gap-2">
              <Link href={`/assets/${asset.id}`}>{asset.name}</Link>
              <Text color="secondary">
                {KIND_NAMES[asset.kind]}
                {placeText(asset) && `. ${placeText(asset)}`}
                {asset.verification_status && `. ${PROOF_NAMES[asset.verification_status]}`}
              </Text>
            </div>
            <Text type="supporting" color="secondary" wordBreak="break-all">
              {asset.target}
            </Text>
          </li>
        ))}
      </ul>
    </section>
  );
}
