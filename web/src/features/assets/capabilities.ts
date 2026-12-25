import type { Category, CategoryInfo, ScanType } from "../../types/api.ts";

/** The scan types a scanner can run today, for source code or for a live target. */
export function availableScans(
  categories: CategoryInfo[],
  category: Category,
  isSource: boolean,
): ScanType[] {
  return (categories.find((item) => item.category === category)?.assessments ?? [])
    .filter((item) => item.available && (item.approach === "source") === isSource)
    .flatMap((item) => item.scan_type ?? []);
}
