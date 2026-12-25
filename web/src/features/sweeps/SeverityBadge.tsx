import { Badge } from "@astryxdesign/core/Badge";

import type { Severity } from "../../types/api";
import { SEVERITY_NAMES } from "./labels";

// Color marks severity, always together with its name.
const VARIANTS = { critical: "error", high: "orange", medium: "yellow", low: "blue", info: "neutral" } as const;

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <Badge variant={VARIANTS[severity]} label={SEVERITY_NAMES[severity]} />;
}
