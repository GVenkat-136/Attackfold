import { Text } from "@astryxdesign/core/Text";

import type { HubAsset, Severity } from "../../types/api";
import { SEVERITY_NAMES } from "../sweeps/labels";
import { SeverityBadge } from "../sweeps/SeverityBadge";

/** "Not scanned", "failed" and "no open findings" must never read the same. */
export function OpenFindings({ asset }: { asset: HubAsset }) {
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
