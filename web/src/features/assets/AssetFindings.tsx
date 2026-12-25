import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import { FindingFilters } from "../findings/FindingFilters";
import { FindingResults, OPEN_ONLY } from "../findings/FindingResults";

/** Everything found on this Asset, across its versions. */
type Props = { hubId: string; assetId: string; version: number; note?: string };

export function AssetFindings({ hubId, assetId, version, note }: Props) {
  const [filters, setFilters] = useState({ ...OPEN_ONLY, asset_id: assetId });
  return (
    <section aria-labelledby="findings-heading" className="flex flex-col gap-4 border-t border-border pt-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-col">
          <Heading level={2} id="findings-heading">
            Findings
          </Heading>
          {note && (
            <Text type="supporting" color="secondary">
              {note}
            </Text>
          )}
        </div>
        <FindingFilters value={filters} onChange={setFilters} />
      </div>
      <FindingResults key={version} hubId={hubId} filters={filters} />
    </section>
  );
}
