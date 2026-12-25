import type { FindingStatus, FindingSummary, Severity } from "../../types/api.ts";

export const FINDING_STATUS_NAMES: Record<FindingStatus, string> = {
  open: "Open",
  fixed: "Fixed",
  accepted_risk: "Accepted Risk",
  dismissed: "Dismissed",
};

export const needsReason = (status: FindingStatus) =>
  status === "accepted_risk" || status === "dismissed";

/** "" means any. The server takes the same names. */
export type Filters = {
  status: FindingStatus | "";
  severity: Severity | "";
  category: "secrets" | "deps" | "code" | "";
  asset_id: string;
};

export function matches(finding: FindingSummary, filters: Filters): boolean {
  return (
    (!filters.status || finding.status === filters.status) &&
    (!filters.severity || finding.severity === filters.severity) &&
    (!filters.category || finding.scanner.startsWith(`${filters.category}-`)) &&
    (!filters.asset_id || finding.asset_id === filters.asset_id)
  );
}

export function query(filters: Filters): string {
  const set = Object.entries(filters).filter(([, value]) => value !== "");
  return new URLSearchParams(set).toString();
}
