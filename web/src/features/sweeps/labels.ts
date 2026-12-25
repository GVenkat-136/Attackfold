import type { Severity, SweepStatus, SweepSummary } from "../../types/api";

export const SEVERITY_NAMES: Record<Severity, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  info: "Info",
};

export const STATUS_NAMES: Record<SweepStatus, string> = {
  queued: "Queued",
  running: "Running",
  finished: "Finished",
  failed: "Failed",
};

export const isWaiting = (status: SweepStatus) => status === "queued" || status === "running";

/** "No findings", "not finished" and "failed" must never read the same. */
export function outcome(sweep: Pick<SweepSummary, "status" | "finding_count">): string {
  if (sweep.status === "queued") return "Queued. It will start soon.";
  if (sweep.status === "running") return "Running";
  if (sweep.status === "failed") return "Failed. No result.";
  if (sweep.finding_count === 0) return "No findings";
  return sweep.finding_count === 1 ? "1 finding" : `${sweep.finding_count} findings`;
}

export const versionName = (version: string | null) => version ?? "Default branch";

/** The scan types a scanner exists for. The server makes the real decision. */
export const SCANNABLE = ["secrets", "dependencies", "containers_sbom", "code"];
