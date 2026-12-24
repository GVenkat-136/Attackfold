import { Avatar } from "@astryxdesign/core/Avatar";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import type { PersonSummary } from "../../types/api";

export function MembersPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const people = useResource<PersonSummary[]>(`/api/v1/hubs/${hubId}/members`);

  if (!people.result) return <Loading />;
  if (!people.result.ok) return <LoadError {...people.result} onRetry={() => void people.reload()} />;

  return (
    <>
      <PageHeader
        title="Members"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Members" }]}
      />
      <ul className="flex flex-col">
        {people.result.data.map((person) => (
          <li key={person.user_id} className="flex items-center gap-3 border-b border-border py-3">
            <Avatar src={person.avatar_url ?? undefined} name={person.name} size={32} />
            <div className="flex min-w-0 flex-col">
              <Text>{person.name}</Text>
              <Text type="supporting" color="secondary" wordBreak="break-all">
                {person.email}
              </Text>
            </div>
          </li>
        ))}
      </ul>
      <section aria-labelledby="invites-heading" className="flex flex-col gap-3">
        <Heading level={2} id="invites-heading">
          Invites and Roles
        </Heading>
        <InProgressNotice
          summary="You cannot invite people or change Hub roles yet."
          planned={["Invite by email with a role", "Change and remove Hub members", "Revoke pending invites"]}
        />
      </section>
    </>
  );
}
