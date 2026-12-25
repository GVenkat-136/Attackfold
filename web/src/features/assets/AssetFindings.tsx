import { Heading } from "@astryxdesign/core/Heading";
import { useState } from "react";

import { FindingFilters } from "../findings/FindingFilters";
import { FindingResults, OPEN_ONLY } from "../findings/FindingResults";

/** Everything found on this Asset, across its versions. */
export function AssetFindings({ hubId, assetId, version }: { hubId: string; assetId: string; version: number }) {
  const [filters, setFilters] = useState({ ...OPEN_ONLY, asset_id: assetId });
  return (
    <section aria-labelledby="findings-heading" className="flex flex-col gap-4">
      <Heading level={2} id="findings-heading">
        Findings
      </Heading>
      <FindingFilters value={filters} onChange={setFilters} />
      <FindingResults key={version} hubId={hubId} filters={filters} />
    </section>
  );
}
