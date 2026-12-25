import type { AssetKind, CategoryInfo, ScanType } from "../../types/api.ts";

/** The chosen kind's scan types that a scanner can run today. */
export function availableScans(categories: CategoryInfo[], kind: AssetKind): ScanType[] {
  return (categories.find((item) => item.kind === kind)?.assessments ?? [])
    .filter((item) => item.available)
    .flatMap((item) => item.scan_type ?? []);
}
