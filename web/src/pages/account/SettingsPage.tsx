import { Button } from "@astryxdesign/core/Button";

import { LOGOUT_ALL_PATH } from "../../features/auth/authPaths";
import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { Section } from "../../features/shell/Section";
import { useWorkspace } from "../../features/shell/workspace";

export function SettingsPage() {
  const { leave } = useWorkspace();
  return (
    <>
      <PageHeader title="Settings" crumbs={[{ label: "Account" }, { label: "Settings" }]} />
      <Section title="Sessions" description="Ends your sessions on every device, including this one.">
        <Button label="Sign Out Everywhere" variant="destructive" onClick={() => void leave(LOGOUT_ALL_PATH)} />
      </Section>
      <Section title="Sign-in Accounts">
        <InProgressNotice
          summary="You cannot link more accounts or add an email address yet."
          planned={["Link GitHub, GitLab, Bitbucket and Azure DevOps", "Add a work email address"]}
        />
      </Section>
    </>
  );
}
