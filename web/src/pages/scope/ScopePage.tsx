import { Button } from "@astryxdesign/core/Button";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { AssetList } from "../../features/assets/AssetList";
import { EditScope } from "../../features/scopes/EditScope";
import { ScopeFacts } from "../../features/scopes/ScopeFacts";
import { PageHeader } from "../../features/shell/PageHeader";
import { ROLE_NAMES } from "../../features/shell/roles";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { ScopeDetail, ScopeRequest } from "../../types/api";

export function ScopePage() {
  const scopeId = encodeURIComponent(useParams().scopeId ?? "");
  const scope = useResource<ScopeDetail>(`/api/v1/scopes/${scopeId}`);
  const [isEditing, setEditing] = useState(false);

  const { reloadScopes } = useWorkspace();
  useShowHub(scope.result?.ok ? scope.result.data.hub_id : null);

  if (!scope.result) return <Loading />;
  if (!scope.result.ok) return <LoadError {...scope.result} onRetry={() => void scope.reload()} />;
  const detail = scope.result.data;

  async function save(changes: ScopeRequest) {
    const result = await request(`/api/v1/scopes/${scopeId}`, "PATCH", changes);
    if (!result.ok) return result.message;
    await Promise.all([scope.reload(), reloadScopes()]);
    setEditing(false);
    return null;
  }

  return (
    <>
      <PageHeader
        title={detail.name}
        crumbs={[{ label: detail.hub_name, href: `/hubs/${detail.hub_id}` }, { label: detail.name }]}
        meta={<Text color="secondary">Your role: {ROLE_NAMES[detail.role]}.</Text>}
        actions={
          <>
            {detail.can_rename && !isEditing && (
              <Button label="Edit Scope" size="sm" onClick={() => setEditing(true)} />
            )}
            {detail.can_manage_members && <Link href={`/scopes/${detail.id}/members`}>Manage Members</Link>}
          </>
        }
      />
      {isEditing ? (
        <EditScope scope={detail} onSave={save} onCancel={() => setEditing(false)} />
      ) : (
        <ScopeFacts scope={detail} />
      )}
      <AssetList scopeId={detail.id} canManage={detail.can_manage_assets} />
    </>
  );
}
