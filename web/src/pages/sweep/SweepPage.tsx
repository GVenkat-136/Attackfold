import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Spinner } from "@astryxdesign/core/Spinner";
import { Text } from "@astryxdesign/core/Text";
import { Package } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { FindingFilters } from "../../features/findings/FindingFilters";
import { matches, type Filters } from "../../features/findings/status";
import { Facts } from "../../features/shell/Facts";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import { FindingList } from "../../features/sweeps/FindingList";
import { SweepCoverage } from "../../features/sweeps/SweepCoverage";
import { SeverityBadge } from "../../features/sweeps/SeverityBadge";
import { isWaiting, outcome, SEVERITY_NAMES, STATUS_NAMES, versionName } from "../../features/sweeps/labels";
import { when } from "../../features/sweeps/SweepRows";
import { usePolling } from "../../features/sweeps/usePolling";
import type { Severity, SweepDetail, SweepSummary } from "../../types/api";

// From the request to the result, so it includes any time spent waiting.
function duration(from: string, to: string) {
  const seconds = Math.max(0, Math.round((Date.parse(to) - Date.parse(from)) / 1000));
  return seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

export function SweepPage() {
  const sweepId = encodeURIComponent(useParams().sweepId ?? "");
  const sweep = useResource<SweepDetail>(`/api/v1/sweeps/${sweepId}`);
  const navigate = useNavigate();
  const { me } = useWorkspace();
  const [error, setError] = useState<string | null>(null);
  // Everything this Sweep found, until a filter is chosen.
  const [filters, setFilters] = useState<Filters>({ status: "", severity: "", category: "", asset_id: "" });
  useShowHub(sweep.result?.ok ? sweep.result.data.hub_id : null);
  usePolling(sweep.result?.ok === true && isWaiting(sweep.result.data.status), sweep.reload);

  if (!sweep.result) return <Loading />;
  if (!sweep.result.ok) return <LoadError {...sweep.result} onRetry={() => void sweep.reload()} />;
  const detail = sweep.result.data;
  const shown = detail.findings.filter((finding) => matches(finding, filters));

  async function retry() {
    setError(null);
    const versions = detail.version ? [detail.version] : [];
    const path = `/api/v1/assets/${detail.asset_id}/sweeps`;
    const result = await request<SweepSummary[]>(path, "POST", { versions });
    if (result.ok) void navigate(`/sweeps/${result.data[0]?.id}`);
    else setError(result.message);
  }

  return (
    <>
      <PageHeader
        title={`Sweep of ${detail.asset_name}`}
        crumbs={[
          { label: me.hubs.find((h) => h.id === detail.hub_id)?.name ?? "Hub", href: `/hubs/${detail.hub_id}` },
          { label: detail.scope_name, href: `/scopes/${detail.scope_id}` },
          { label: detail.asset_name, href: `/assets/${detail.asset_id}` },
          { label: "Sweep" },
        ]}
        actions={
          detail.has_sbom && (
            <Button label="SBOM Inventory" icon={<Package aria-hidden="true" size={18} />} onClick={() => void navigate(`/sweeps/${detail.id}/sbom`)} />
          )
        }
      >
        <Facts
          label="Sweep summary"
          items={[
            ["Status", STATUS_NAMES[detail.status]],
            ["Version", versionName(detail.version)],
            ["Requested", when(detail.created_at)],
            ["Commit", detail.commit?.slice(0, 12)],
            ["Duration", detail.finished_at && duration(detail.created_at, detail.finished_at)],
            ["Findings", detail.status === "finished" && String(detail.finding_count)],
          ]}
        />
      </PageHeader>
      {error && <Banner status="error" role="alert" title={error} />}
      {/* Kept in the page for screen readers, without taking space when there is nothing to say. */}
      <div role="status" className={isWaiting(detail.status) ? "" : "sr-only"}>
        {isWaiting(detail.status) && (
          <div className="flex items-center gap-3">
            <Spinner />
            <Text>{outcome(detail)}</Text>
          </div>
        )}
      </div>
      {detail.status === "failed" && (
        <>
          <Banner status="error" title="This Sweep failed" description={detail.message ?? undefined} />
          {detail.can_run && (
            <div>
              <Button label="Run Again" variant="primary" onClick={() => void retry()} />
            </div>
          )}
        </>
      )}
      {!isWaiting(detail.status) && <SweepCoverage sweep={detail} />}
      {detail.status === "finished" && detail.message && (
        <Banner status="warning" title={detail.message} />
      )}
      {detail.status === "finished" && detail.findings.length === 0 && !detail.message && (
        <EmptyState
          title="No Findings"
          description="The scans listed above found nothing in this version. This does not prove it is safe."
        />
      )}
      {detail.findings.length > 0 && (
        <>
          {/* Each count also filters the list. */}
          <div role="group" aria-label="Findings by severity" className="flex flex-wrap gap-2">
            {(Object.keys(SEVERITY_NAMES) as Severity[]).map((severity) => {
              const count = detail.findings.filter((finding) => finding.severity === severity).length;
              const isChosen = filters.severity === severity;
              return (
                count > 0 && (
                  <button
                    key={severity}
                    type="button"
                    aria-pressed={isChosen}
                    onClick={() => setFilters({ ...filters, severity: isChosen ? "" : severity })}
                    className={`flex min-w-32 items-center justify-between gap-3 rounded-lg border px-3 py-2 hover:bg-accent-muted ${isChosen ? "border-2 border-primary" : "border-border"}`}
                  >
                    <SeverityBadge severity={severity} />
                    <Text weight="semibold">{count}</Text>
                  </button>
                )
              );
            })}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Text type="supporting" color="secondary">
              Unconfirmed means nothing has proven yet that it can be used against you.
              {detail.finding_count > detail.findings.length && ` Showing the first ${detail.findings.length}.`}
            </Text>
            <FindingFilters value={filters} onChange={setFilters} />
          </div>
          {shown.length === 0 && <Text as="p">No findings match these filters.</Text>}
          <FindingList findings={shown} onChanged={() => void sweep.reload()} />
        </>
      )}
    </>
  );
}
