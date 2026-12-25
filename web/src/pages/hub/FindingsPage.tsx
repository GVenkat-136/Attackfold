import { useState } from "react";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { FindingFilters } from "../../features/findings/FindingFilters";
import { FindingResults, OPEN_ONLY } from "../../features/findings/FindingResults";
import { PageHeader } from "../../features/shell/PageHeader";
import { useWorkspace } from "../../features/shell/workspace";
import type { AssetOption } from "../../types/api";

export function FindingsPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const assets = useResource<AssetOption[]>(`/api/v1/hubs/${hubId}/finding-assets`);
  const [filters, setFilters] = useState(OPEN_ONLY);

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
      <FindingResults hubId={hubId} filters={filters} />
    </>
  );
}
