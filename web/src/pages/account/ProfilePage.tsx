import { Avatar } from "@astryxdesign/core/Avatar";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";

import { PageHeader } from "../../features/shell/PageHeader";
import { ROLE_NAMES } from "../../features/shell/roles";
import { Section } from "../../features/shell/Section";
import { useWorkspace } from "../../features/shell/workspace";

export function ProfilePage() {
  const { me } = useWorkspace();
  return (
    <>
      <PageHeader title="Profile" crumbs={[{ label: "Account" }, { label: "Profile" }]} />
      <Section title="Details" description="These come from the account you signed in with.">
        <div className="flex min-w-0 items-center gap-4">
          <Avatar src={me.user.avatar_url ?? undefined} name={me.user.name} size={64} />
          <div className="flex min-w-0 flex-col gap-1">
            <Text weight="bold">{me.user.name}</Text>
            <Text color="secondary" wordBreak="break-all">
              {me.user.email}
            </Text>
          </div>
        </div>
      </Section>
      <Section title="Your Hubs" description="Each Hub you belong to, and your role there.">
        <ul className="flex w-full flex-col">
          {me.hubs.map((hub) => (
            <li key={hub.id} className="flex justify-between gap-3 border-b border-border py-2 last:border-b-0">
              <Link href={`/hubs/${hub.id}`}>{hub.name}</Link>
              <Text color="secondary">{ROLE_NAMES[hub.role]}</Text>
            </li>
          ))}
        </ul>
      </Section>
    </>
  );
}
