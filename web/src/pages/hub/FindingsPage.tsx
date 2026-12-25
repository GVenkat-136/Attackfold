import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { FindingFilters } from "../../features/findings/FindingFilters";
import { query, type Filters } from "../../features/findings/status";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import { FindingList } from "../../features/sweeps/FindingList";
import type { AssetOption, FindingSummary } from "../../types/api";

// Handled findings stay out of the way until asked for.
const START: Filters = { status: "open", severity: "", category: "", asset_id: "" };

function Results({ path, filters }: { path: string; filters: Filters }) {
  const findings = useResource<FindingSummary[]>(path);
  if (!findings.result) return <Loading />;
  if (!findings.result.ok) return <LoadError {...findings.result} onRetry={() => void findings.reload()} />;
  const list = findings.result.data;
  const isStart = query(filters) === query(START);
  return (
    <>
      {list.length === 500 && <Text>Showing the first 500 findings.</Text>}
      {list.length === 0 && (
        <EmptyState
          title={isStart ? "No Open Findings" : "No Matching Findings"}
          description={
            isStart
              ? "Change the Status filter to see handled ones. An Asset with no Sweep has not been checked."
              : "No findings match these filters. Change a filter to see more."
          }
        />
      )}
      {/* Always present, so its "saved" message survives the last row leaving. */}
      <FindingList findings={list} onChanged={() => void findings.reload()} />
    </>
  );
}

export function FindingsPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const assets = useResource<AssetOption[]>(`/api/v1/hubs/${hubId}/finding-assets`);
  const [filters, setFilters] = useState(START);

  return (
    <>
      <PageHeader
        title="Findings"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Findings" }]}
      />
      <FindingFilters
        value={filters}
        onChange={setFilters}
        assets={assets.result?.ok ? assets.result.data : []}
      />
      <Results path={`/api/v1/hubs/${hubId}/findings?${query(filters)}`} filters={filters} />
    </>
  );
}
