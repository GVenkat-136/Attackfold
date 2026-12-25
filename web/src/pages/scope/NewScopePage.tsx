import { Text } from "@astryxdesign/core/Text";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { ScopeForm } from "../../features/scopes/ScopeForm";
import { PageHeader } from "../../features/shell/PageHeader";
import { useWorkspace } from "../../features/shell/workspace";
import type { ScopeDetail, ScopeRequest } from "../../types/api";
import { NotFoundPage } from "../NotFoundPage";

export function NewScopePage() {
  const { hubId } = useParams();
  const { me, reloadScopes } = useWorkspace();
  const navigate = useNavigate();
  const hub = me.hubs.find((item) => item.id === hubId);
  if (!hub) return <NotFoundPage />;
  const home = `/hubs/${hub.id}`;

  async function create(scope: ScopeRequest) {
    const result = await request<ScopeDetail>(`/api/v1/hubs/${hub!.id}/scopes`, "POST", scope);
    if (!result.ok) return result.message;
    await reloadScopes();
    void navigate(`/scopes/${result.data.id}`);
    return null;
  }

  return (
    <>
      <PageHeader
        title="New Scope"
        crumbs={[{ label: hub.name, href: home }, { label: "New Scope" }]}
        meta={<Text color="secondary">A Scope is a product or program that you test.</Text>}
      />
      {hub.role === "auditor" ? (
        <Text as="p">Only an Owner or Operator can create a Scope.</Text>
      ) : (
        <ScopeForm action="Create Scope" onSave={create} onCancel={() => void navigate(home)} />
      )}
    </>
  );
}
