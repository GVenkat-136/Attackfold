import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { IconButton } from "@astryxdesign/core/IconButton";
import { Text } from "@astryxdesign/core/Text";
import { Pencil, Trash2, Users } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { AssetList } from "../../features/assets/AssetList";
import { EditScope } from "../../features/scopes/EditScope";
import { ScopeFacts } from "../../features/scopes/ScopeFacts";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { ScopeDetail, ScopeRequest } from "../../types/api";

export function ScopePage() {
  const scopeId = encodeURIComponent(useParams().scopeId ?? "");
  const scope = useResource<ScopeDetail>(`/api/v1/scopes/${scopeId}`);
  const [isEditing, setEditing] = useState(false);
  const [isDeleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { reloadScopes } = useWorkspace();
  const navigate = useNavigate();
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

  async function remove() {
    const result = await request(`/api/v1/scopes/${scopeId}`, "DELETE");
    setDeleting(false);
    if (!result.ok) return setError(result.message);
    await reloadScopes();
    void navigate(`/hubs/${detail.hub_id}`);
  }

  return (
    <>
      <PageHeader
        title={detail.name}
        crumbs={[{ label: detail.hub_name, href: `/hubs/${detail.hub_id}` }, { label: detail.name }]}
        meta={
          detail.description && (
            <Text as="p" color="secondary" wordBreak="break-word">
              {detail.description}
            </Text>
          )
        }
        actions={
          <>
            {detail.can_rename && !isEditing && (
              <IconButton
                label="Edit Scope"
                tooltip="Edit Scope"
                icon={<Pencil aria-hidden="true" size={18} />}
                onClick={() => setEditing(true)}
              />
            )}
            {detail.can_manage_members && (
              <IconButton
                label="Manage Members"
                tooltip="Manage Members"
                icon={<Users aria-hidden="true" size={18} />}
                onClick={() => void navigate(`/scopes/${detail.id}/members`)}
              />
            )}
            {detail.can_delete && !isEditing && (
              <IconButton
                label="Delete Scope"
                tooltip="Delete Scope"
                variant="ghost"
                icon={<Trash2 aria-hidden="true" size={18} />}
                onClick={() => setDeleting(true)}
              />
            )}
          </>
        }
      >
        {!isEditing && <ScopeFacts scope={detail} />}
      </PageHeader>
      {error && <Banner status="error" role="alert" title={error} />}
      {isEditing && <EditScope scope={detail} onSave={save} onCancel={() => setEditing(false)} />}
      <AssetList hubId={detail.hub_id} scopeId={detail.id} canManage={detail.can_manage_assets} />
      <AlertDialog
        isOpen={isDeleting}
        onOpenChange={setDeleting}
        title="Delete Scope?"
        description={`${detail.name} and all its Assets, Sweeps and findings will be removed for everyone. This cannot be undone.`}
        actionLabel="Delete Scope"
        onAction={() => void remove()}
      />
    </>
  );
}
