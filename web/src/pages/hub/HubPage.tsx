import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { CRITICALITY_NAMES } from "../../features/scopes/scopeOptions";
import { NameForm } from "../../features/shell/NameForm";
import { PageHeader } from "../../features/shell/PageHeader";
import { planText } from "../../features/shell/planText";
import { ROLE_NAMES } from "../../features/shell/roles";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import type { Criticality, HubDetail, ScopeSummary } from "../../types/api";

export function HubPage() {
  const { refresh } = useWorkspace();
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const navigate = useNavigate();
  const hub = useResource<HubDetail>(`/api/v1/hubs/${hubId}`);
  const scopes = useResource<ScopeSummary[]>(`/api/v1/hubs/${hubId}/scopes`);
  const [form, setForm] = useState<"rename" | null>(null);
  const [search, setSearch] = useState("");
  const [criticality, setCriticality] = useState<Criticality | null>(null);

  if (!hub.result || !scopes.result) return <Loading />;
  if (!hub.result.ok) return <LoadError {...hub.result} onRetry={() => void hub.reload()} />;
  if (!scopes.result.ok) return <LoadError {...scopes.result} onRetry={() => void scopes.reload()} />;
  const detail = hub.result.data;
  const list = scopes.result.data;
  const wanted = search.trim().toLowerCase();
  const shown = list.filter(
    (scope) =>
      scope.name.toLowerCase().includes(wanted) &&
      (!criticality || scope.criticality === criticality),
  );

  async function rename(name: string) {
    const result = await request(`/api/v1/hubs/${hubId}`, "PATCH", { name });
    if (!result.ok) return result.message;
    await Promise.all([hub.reload(), refresh()]);
    setForm(null);
    return null;
  }

  const createButton = <Button label="Create Scope" variant="primary" onClick={() => void navigate(`/hubs/${hubId}/scopes/new`)} />;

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
          {detail.can_create_scope && list.length > 0 && createButton}
        </div>
        {list.length === 0 && (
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
        <div className="flex flex-wrap gap-3">
          {list.length > 8 && (
            <div className="w-full max-w-sm">
              <TextInput label="Search Scopes" value={search} onChange={setSearch} placeholder="Type a Scope name" />
            </div>
          )}
          {list.some((scope) => scope.criticality) && (
            <div className="w-full max-w-48">
              <Selector
                label="Criticality"
                placeholder="All"
                hasClear
                options={Object.entries(CRITICALITY_NAMES).map(([value, label]) => ({ value, label }))}
                value={criticality}
                onChange={(value) => setCriticality(value as Criticality | null)}
              />
            </div>
          )}
        </div>
        {(wanted || criticality) && (
          <Text type="supporting" color="secondary" role="status">
            {shown.length === 0 ? "No Scope matches." : `Showing ${shown.length} of ${list.length}.`}
          </Text>
        )}
        <ul className="flex flex-col">
          {shown.map((scope) => (
            <li key={scope.id} className="flex flex-wrap justify-between gap-2 border-t border-border px-2 py-3 transition-colors hover:bg-accent-muted">
              <Link href={`/scopes/${scope.id}`}>{scope.name}</Link>
              <Text color="secondary">
                {scope.criticality && `${CRITICALITY_NAMES[scope.criticality]} criticality. `}
                {ROLE_NAMES[scope.role]}
              </Text>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
