import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useEffect, useState } from "react";
import { useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { AssetList } from "../../features/assets/AssetList";
import { NameForm } from "../../features/shell/NameForm";
import { ROLE_NAMES } from "../../features/shell/roles";
import { LoadError, Loading } from "../../features/shell/States";
import type { ScopeDetail } from "../../types/api";

export function ScopePage({ onHubKnown }: { onHubKnown: (hubId: string) => void }) {
  const scopeId = encodeURIComponent(useParams().scopeId ?? "");
  const scope = useResource<ScopeDetail>(`/api/v1/scopes/${scopeId}`);
  const [isRenaming, setRenaming] = useState(false);

  const hubId = scope.result?.ok ? scope.result.data.hub_id : null;
  useEffect(() => {
    if (hubId) onHubKnown(hubId);
  }, [hubId, onHubKnown]);

  if (!scope.result) return <Loading />;
  if (!scope.result.ok) return <LoadError {...scope.result} onRetry={() => void scope.reload()} />;
  const detail = scope.result.data;

  async function rename(name: string) {
    const result = await request(`/api/v1/scopes/${scopeId}`, "PATCH", { name });
    if (!result.ok) return result.message;
    await scope.reload();
    setRenaming(false);
    return null;
  }

  return (
    <>
      <div className="flex flex-col gap-2">
        <div>
          <Link href={`/hubs/${detail.hub_id}`}>{detail.hub_name}</Link>
        </div>
        <Heading level={1}>{detail.name}</Heading>
        <Text color="secondary">Your role: {ROLE_NAMES[detail.role]}.</Text>
        <div className="flex flex-wrap items-center gap-3">
          {detail.can_rename && !isRenaming && (
            <Button label="Rename Scope" size="sm" onClick={() => setRenaming(true)} />
          )}
          {detail.can_manage_members && <Link href={`/scopes/${detail.id}/members`}>Manage Members</Link>}
        </div>
      </div>
      {isRenaming && (
        <NameForm label="Scope Name" action="Save Name" initialName={detail.name} onSave={rename} onCancel={() => setRenaming(false)} />
      )}
      <AssetList scopeId={detail.id} canManage={detail.can_manage_assets} />
    </>
  );
}
