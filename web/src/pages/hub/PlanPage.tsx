import { Card } from "@astryxdesign/core/Card";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useParams } from "react-router";

import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { planText } from "../../features/shell/planText";
import { LoadError } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import { NotFoundPage } from "../NotFoundPage";

export function PlanPage() {
  const { hubId } = useParams();
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  if (!hub) return <NotFoundPage />;
  if (hub.role !== "owner") {
    return <LoadError status={403} message="Only a Hub Owner can see the plan." onRetry={() => {}} />;
  }

  return (
    <>
      <PageHeader
        title="Plan and Usage"
        crumbs={[{ label: hub.name, href: `/hubs/${hub.id}` }, { label: "Plan and Usage" }]}
      />
      <Card>
        <div className="flex flex-col gap-2">
          <Heading level={2}>Current Plan</Heading>
          <Text as="p">{planText(hub.plan, hub.trial_ends_at)}.</Text>
        </div>
      </Card>
      <InProgressNotice
        summary="Usage counts and plan changes are not available yet."
        planned={["Usage against each limit", "Upgrade and downgrade"]}
      />
    </>
  );
}
