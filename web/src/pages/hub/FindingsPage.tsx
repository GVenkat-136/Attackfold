import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Text } from "@astryxdesign/core/Text";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import { FindingList } from "../../features/sweeps/FindingList";
import type { FindingSummary } from "../../types/api";

export function FindingsPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const findings = useResource<FindingSummary[]>(`/api/v1/hubs/${hubId}/findings`);

  if (!findings.result) return <Loading />;
  if (!findings.result.ok) return <LoadError {...findings.result} onRetry={() => void findings.reload()} />;

  return (
    <>
      <PageHeader
        title="Findings"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Findings" }]}
      />
      {findings.result.data.length === 0 ? (
        <EmptyState
          title="No Findings to Show"
          description="Findings appear here after a Sweep. An Asset with no Sweep has not been checked."
        />
      ) : (
        <>
          {findings.result.data.length === 500 && <Text>Showing the first 500 findings.</Text>}
          <FindingList findings={findings.result.data} />
        </>
      )}
    </>
  );
}
