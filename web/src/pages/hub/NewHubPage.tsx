import { Heading } from "@astryxdesign/core/Heading";
import { useNavigate } from "react-router";

import { request } from "../../features/api/client";
import { NameForm } from "../../features/shell/NameForm";
import type { HubDetail } from "../../types/api";

export function NewHubPage({ onHubsChanged }: { onHubsChanged: () => Promise<void> }) {
  const navigate = useNavigate();

  async function create(name: string) {
    const result = await request<HubDetail>("/api/v1/hubs", "POST", { name });
    if (!result.ok) return result.message;
    await onHubsChanged();
    void navigate(`/hubs/${result.data.id}`);
    return null;
  }

  return (
    <>
      <Heading level={1}>Create a Hub</Heading>
      <NameForm label="Hub Name" action="Create Hub" onSave={create} onCancel={() => void navigate("/")} />
    </>
  );
}
