import { useNavigate } from "react-router";

import { request } from "../../features/api/client";
import { NameForm } from "../../features/shell/NameForm";
import { PageHeader } from "../../features/shell/PageHeader";
import { useWorkspace } from "../../features/shell/workspace";
import type { HubDetail } from "../../types/api";

export function NewHubPage() {
  const { refresh } = useWorkspace();
  const navigate = useNavigate();

  async function create(name: string) {
    const result = await request<HubDetail>("/api/v1/hubs", "POST", { name });
    if (!result.ok) return result.message;
    await refresh();
    void navigate(`/hubs/${result.data.id}`);
    return null;
  }

  return (
    <>
      <PageHeader title="Create a Hub" crumbs={[{ label: "Create a Hub" }]} />
      <NameForm label="Hub Name" action="Create Hub" onSave={create} onCancel={() => void navigate("/")} />
    </>
  );
}
