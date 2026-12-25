import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { NameForm } from "../../features/shell/NameForm";
import { PageHeader } from "../../features/shell/PageHeader";
import { planText } from "../../features/shell/planText";
import { ROLE_NAMES } from "../../features/shell/roles";
import { LoadError, Loading } from "../../features/shell/States";
import { useOpenRequest } from "../../features/shell/useOpenRequest";
import { useWorkspace } from "../../features/shell/workspace";
import type { HubDetail, ScopeDetail, ScopeSummary } from "../../types/api";

export function HubPage() {
  const { refresh } = useWorkspace();
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const navigate = useNavigate();
  const hub = useResource<HubDetail>(`/api/v1/hubs/${hubId}`);
  const scopes = useResource<ScopeSummary[]>(`/api/v1/hubs/${hubId}/scopes`);
  const [form, setForm] = useState<"rename" | "scope" | null>(null);
  useOpenRequest("scope", () => setForm("scope"));

  if (!hub.result || !scopes.result) return <Loading />;
  if (!hub.result.ok) return <LoadError {...hub.result} onRetry={() => void hub.reload()} />;
  if (!scopes.result.ok) return <LoadError {...scopes.result} onRetry={() => void scopes.reload()} />;
  const detail = hub.result.data;
  const list = scopes.result.data;

  async function rename(name: string) {
    const result = await request(`/api/v1/hubs/${hubId}`, "PATCH", { name });
    if (!result.ok) return result.message;
    await Promise.all([hub.reload(), refresh()]);
    setForm(null);
    return null;
  }

  async function createScope(name: string) {
    const result = await request<ScopeDetail>(`/api/v1/hubs/${hubId}/scopes`, "POST", { name });
    if (!result.ok) return result.message;
    void navigate(`/scopes/${result.data.id}`);
    return null;
  }

  const createButton = <Button label="Create Scope" variant="primary" onClick={() => setForm("scope")} />;

  return (
    <>
      <PageHeader
        title={detail.name}
        crumbs={[{ label: detail.name }]}
        meta={
          <Text color="secondary">
            {ROLE_NAMES[detail.role]}. {planText(detail.plan, detail.trial_ends_at)}.
          </Text>
        }
        actions={
          detail.can_rename && form !== "rename" && <Button label="Rename Hub" size="sm" onClick={() => setForm("rename")} />
        }
      />
      {form === "rename" && (
        <NameForm label="Hub Name" action="Save Name" initialName={detail.name} onSave={rename} onCancel={() => setForm(null)} />
      )}
      <nav aria-label="All results" className="flex flex-wrap gap-4">
        <Link href={`/hubs/${hubId}/assets`}>All Assets</Link>
        <Link href={`/hubs/${hubId}/findings`}>All Findings</Link>
        <Link href={`/hubs/${hubId}/sweeps`}>All Sweeps</Link>
      </nav>
      <section aria-labelledby="scopes-heading" className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Heading level={2} id="scopes-heading">
            Scopes
          </Heading>
          {detail.can_create_scope && list.length > 0 && form !== "scope" && createButton}
        </div>
        {form === "scope" && (
          <NameForm label="Scope Name" action="Create Scope" onSave={createScope} onCancel={() => setForm(null)} />
        )}
        {list.length === 0 && form !== "scope" && (
          <EmptyState
            title="No Scopes Yet"
            description={
              detail.can_create_scope
                ? "A Scope is a product or program that you test."
                : "You have not been added to a Scope. Ask a Hub Owner to add you."
            }
            actions={detail.can_create_scope ? createButton : undefined}
          />
        )}
        <ul className="flex flex-col">
          {list.map((scope) => (
            <li key={scope.id} className="flex flex-wrap justify-between gap-2 border-t border-border px-2 py-3 transition-colors hover:bg-accent-muted">
              <Link href={`/scopes/${scope.id}`}>{scope.name}</Link>
              <Text color="secondary">{ROLE_NAMES[scope.role]}</Text>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
