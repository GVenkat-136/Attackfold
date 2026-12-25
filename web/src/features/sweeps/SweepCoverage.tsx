import { Text } from "@astryxdesign/core/Text";

import type { SweepDetail } from "../../types/api";
import { SCAN_NAMES } from "../assets/assetOptions";
import { STATUS_NAMES } from "./labels";

/** What was checked and what was not, so an empty list is never read as all clear. */
export function SweepCoverage({ sweep }: { sweep: SweepDetail }) {
  return (
    <div className="flex flex-col gap-1">
      {sweep.scanners.map((scanner) => (
        <Text key={scanner.engine}>
          {scanner.label}: {STATUS_NAMES[scanner.status]}
          <Text color="secondary">
            {" "}
            ({scanner.engine} {scanner.engine_version})
          </Text>
        </Text>
      ))}
      {!sweep.checked_secrets && sweep.scanners.some((s) => s.engine === "trufflehog") && (
        <Text color="secondary">Found secrets were not checked with their providers.</Text>
      )}
      {sweep.not_scanned.map((type) => (
        <Text key={type}>{SCAN_NAMES[type]}: Not scanned. No scanner is available yet.</Text>
      ))}
      {sweep.has_sbom && (
        // A plain anchor, not the router: the server answers with a download.
        <a className="w-fit underline" href={`/api/v1/sweeps/${sweep.id}/sbom`} download>
          Download SBOM (CycloneDX)
        </a>
      )}
    </div>
  );
}
