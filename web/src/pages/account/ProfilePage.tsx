import { Avatar } from "@astryxdesign/core/Avatar";
import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";

import { LOGOUT_ALL_PATH, LOGOUT_PATH } from "../../features/auth/authPaths";
import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { useWorkspace } from "../../features/shell/workspace";

export function ProfilePage() {
  const { me, leave } = useWorkspace();
  return (
    <>
      <PageHeader title="Profile" />
      <Card>
        <div className="flex flex-wrap items-center gap-4">
          <Avatar src={me.user.avatar_url ?? undefined} name={me.user.name} size={64} />
          <div className="flex min-w-0 flex-col gap-1">
            <Text weight="bold">{me.user.name}</Text>
            <Text color="secondary" wordBreak="break-all">
              {me.user.email}
            </Text>
          </div>
        </div>
      </Card>
      <section aria-labelledby="sessions-heading" className="flex flex-col gap-3">
        <Heading level={2} id="sessions-heading">
          Sessions
        </Heading>
        <Text as="p" color="secondary">
          Sign Out Everywhere ends your sessions on every device.
        </Text>
        <div className="flex flex-wrap gap-3">
          <Button label="Sign Out" onClick={() => void leave(LOGOUT_PATH)} />
          <Button label="Sign Out Everywhere" variant="destructive" onClick={() => void leave(LOGOUT_ALL_PATH)} />
        </div>
      </section>
      <InProgressNotice
        summary="You cannot link more accounts or add an email address yet."
        planned={["Link GitHub, GitLab, Bitbucket and Azure DevOps", "Add a work email address"]}
      />
    </>
  );
}
