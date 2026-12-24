import { useParams } from "react-router";

import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { useWorkspace } from "../../features/shell/workspace";
import { NotFoundPage } from "../NotFoundPage";
import { FEATURES, type FeatureName } from "./features";

/** A screen from the design that has nothing working behind it yet. */
export function FeaturePage({ name }: { name: FeatureName }) {
  const { hubId } = useParams();
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  if (!hub) return <NotFoundPage />;
  const { title, summary, planned } = FEATURES[name];
  return (
    <>
      <PageHeader title={title} crumbs={[{ label: hub.name, href: `/hubs/${hub.id}` }, { label: title }]} />
      <InProgressNotice summary={summary} planned={planned} />
    </>
  );
}
