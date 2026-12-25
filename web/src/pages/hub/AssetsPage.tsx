import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { placeText } from "../../features/assets/assetOptions";
import { CATEGORY_NAMES } from "../../features/assets/targetOptions";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import { SEVERITY_NAMES, STATUS_NAMES } from "../../features/sweeps/labels";
import { SeverityBadge } from "../../features/sweeps/SeverityBadge";
import { when } from "../../features/sweeps/SweepRows";
import type { HubAsset, Severity } from "../../types/api";

/** "Not scanned", "failed" and "no open findings" must never read the same. */
function Findings({ asset }: { asset: HubAsset }) {
  if (!asset.last_sweep_status) return <Text color="secondary">Not scanned yet</Text>;
  const found = (Object.keys(SEVERITY_NAMES) as Severity[]).filter((s) => asset.open_findings[s]);
  if (found.length === 0) {
    return (
      <Text color="secondary">
        {asset.last_sweep_status === "finished" ? "No open findings" : "No result yet"}
      </Text>
    );
  }
  return (
    <span className="flex flex-wrap items-center gap-3">
      {found.map((severity) => (
        <span key={severity} className="flex items-center gap-1">
          <SeverityBadge severity={severity} />
          <Text>{asset.open_findings[severity]}</Text>
        </span>
      ))}
    </span>
  );
}

export function AssetsPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const assets = useResource<HubAsset[]>(`/api/v1/hubs/${hubId}/assets`);

  if (!assets.result) return <Loading />;
  if (!assets.result.ok) return <LoadError {...assets.result} onRetry={() => void assets.reload()} />;

  return (
    <>
      <PageHeader
        title="Assets"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Assets" }]}
      />
      {assets.result.data.length === 0 ? (
        <EmptyState
          title="No Assets Yet"
          description="An Asset is one thing to scan. Open a Scope to add one."
        />
      ) : (
        <ul className="flex flex-col">
          {assets.result.data.map((asset) => (
            <li key={asset.id} className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-2 py-3 last:border-b-0 transition-colors hover:bg-accent-muted">
              <div className="flex min-w-0 flex-col">
                <Link href={`/assets/${asset.id}`}>{asset.name}</Link>
                <Text type="supporting" color="secondary">
                  {CATEGORY_NAMES[asset.category]} in {asset.scope_name}
                  {placeText(asset) && `. ${placeText(asset)}`}
                </Text>
              </div>
              <div className="flex flex-col items-start gap-1 sm:items-end">
                <Findings asset={asset} />
                {asset.last_sweep_id && asset.last_sweep_status && asset.last_sweep_at && (
                  <Link href={`/sweeps/${asset.last_sweep_id}`}>
                    Last Sweep: {STATUS_NAMES[asset.last_sweep_status]}, {when(asset.last_sweep_at)}
                  </Link>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
