import { Avatar } from "@astryxdesign/core/Avatar";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { useEffect, useState } from "react";
import { useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { ROLE_NAMES } from "../../features/shell/roles";
import { LoadError, Loading } from "../../features/shell/States";
import type { PersonSummary, Role, ScopeDetail, ScopeMemberSummary } from "../../types/api";

const ROLE_OPTIONS = Object.entries(ROLE_NAMES).map(([value, label]) => ({ value, label }));

export function ScopeMembersPage({ onHubKnown }: { onHubKnown: (hubId: string) => void }) {
  const scopeId = encodeURIComponent(useParams().scopeId ?? "");
  const scope = useResource<ScopeDetail>(`/api/v1/scopes/${scopeId}`);

  const hubId = scope.result?.ok ? scope.result.data.hub_id : null;
  useEffect(() => {
    if (hubId) onHubKnown(hubId);
  }, [hubId, onHubKnown]);

  if (!scope.result) return <Loading />;
  if (!scope.result.ok) return <LoadError {...scope.result} onRetry={() => void scope.reload()} />;
  return <Members scope={scope.result.data} />;
}

function Members({ scope }: { scope: ScopeDetail }) {
  const members = useResource<ScopeMemberSummary[]>(`/api/v1/scopes/${scope.id}/members`);
  const people = useResource<PersonSummary[]>(`/api/v1/hubs/${scope.hub_id}/members`);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [personId, setPersonId] = useState<string | undefined>();
  const [newRole, setNewRole] = useState<Role>("operator");

  if (!members.result || !people.result) return <Loading />;
  if (!members.result.ok) return <LoadError {...members.result} onRetry={() => void members.reload()} />;
  if (!people.result.ok) return <LoadError {...people.result} onRetry={() => void people.reload()} />;
  const list = members.result.data;
  const addable = people.result.data.filter((p) => !list.some((m) => m.user_id === p.user_id));

  async function change(userId: string, role: Role | null) {
    setBusy(true);
    setError(null);
    const path = `/api/v1/scopes/${scope.id}/members/${userId}`;
    const result = role ? await request(path, "PUT", { role }) : await request(path, "DELETE");
    // Reload either way, so the list shows what the server holds.
    await members.reload();
    setError(result.ok ? null : result.message);
    setBusy(false);
    setPersonId(undefined);
  }

  return (
    <>
      <div className="flex flex-col gap-2">
        <div>
          <Link href={`/scopes/${scope.id}`}>{scope.name}</Link>
        </div>
        <Heading level={1}>Scope Members</Heading>
      </div>
      {error && <Banner status="error" role="alert" title={error} />}
      <ul className="flex flex-col">
        {list.map((member) => (
          <li key={member.user_id} className="flex flex-wrap items-center gap-3 border-t border-border py-3">
            <Avatar src={member.avatar_url ?? undefined} name={member.name} size={32} />
            <div className="flex min-w-48 flex-1 flex-col">
              <Text>{member.name}</Text>
              <Text type="supporting" color="secondary" wordBreak="break-all">
                {member.email}
              </Text>
            </div>
            {member.is_hub_owner ? (
              <Text color="secondary">Hub Owner</Text>
            ) : (
              <>
                <div className="w-36">
                  <Selector
                    label={`Role of ${member.name}`}
                    isLabelHidden
                    options={ROLE_OPTIONS}
                    value={member.role}
                    isDisabled={busy}
                    onChange={(role) => void change(member.user_id, role as Role)}
                  />
                </div>
                <Button label="Remove" size="sm" isDisabled={busy} onClick={() => void change(member.user_id, null)} />
              </>
            )}
          </li>
        ))}
      </ul>
      <section aria-labelledby="add-heading" className="flex flex-col gap-3">
        <Heading level={2} id="add-heading">
          Add a Member
        </Heading>
        {addable.length === 0 ? (
          <Text as="p" color="secondary">
            Everyone in this Hub is already a member. Inviting new people is not available yet.
          </Text>
        ) : (
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-64">
              <Selector
                label="Person"
                options={addable.map((p) => ({ value: p.user_id, label: `${p.name} (${p.email})` }))}
                value={personId}
                onChange={(value) => setPersonId(value ?? undefined)}
              />
            </div>
            <div className="w-36">
              <Selector label="Role" options={ROLE_OPTIONS} value={newRole} onChange={(value) => setNewRole(value as Role)} />
            </div>
            <Button
              label="Add Member"
              variant="primary"
              isDisabled={!personId}
              isLoading={busy}
              onClick={() => personId && void change(personId, newRole)}
            />
          </div>
        )}
      </section>
    </>
  );
}
