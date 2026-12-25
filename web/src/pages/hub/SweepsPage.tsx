import { EmptyState } from "@astryxdesign/core/EmptyState";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import { isWaiting } from "../../features/sweeps/labels";
import { SweepRows } from "../../features/sweeps/SweepRows";
import { usePolling } from "../../features/sweeps/usePolling";
import type { SweepSummary } from "../../types/api";

export function SweepsPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const sweeps = useResource<SweepSummary[]>(`/api/v1/hubs/${hubId}/sweeps`);
  usePolling(sweeps.result?.ok === true && sweeps.result.data.some((s) => isWaiting(s.status)), sweeps.reload);

  if (!sweeps.result) return <Loading />;
  if (!sweeps.result.ok) return <LoadError {...sweeps.result} onRetry={() => void sweeps.reload()} />;

  return (
    <>
      <PageHeader
        title="Sweeps"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Sweeps" }]}
      />
      {sweeps.result.data.length === 0 ? (
        <EmptyState title="No Sweeps Yet" description="Open a repository Asset and choose Run Sweep." />
      ) : (
        <SweepRows sweeps={sweeps.result.data} showAsset />
      )}
    </>
  );
}
