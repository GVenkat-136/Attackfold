import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";

import type { SweepSummary } from "../../types/api";
import { outcome, STATUS_NAMES, versionName } from "./labels";

export const when = (iso: string) =>
  new Date(iso).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" });

export function SweepRows({ sweeps, showAsset }: { sweeps: SweepSummary[]; showAsset?: boolean }) {
  return (
    <ul className="flex w-full flex-col">
      {sweeps.map((sweep) => (
        <li key={sweep.id} className="flex flex-col gap-1 border-t border-border px-2 py-3 transition-colors hover:bg-accent-muted">
          <div className="flex flex-wrap justify-between gap-2">
            <Link href={`/sweeps/${sweep.id}`}>
              {showAsset && `${sweep.asset_name}, `}
              {versionName(sweep.version)}, {when(sweep.created_at)}
            </Link>
            <Text color="secondary">{STATUS_NAMES[sweep.status]}</Text>
          </div>
          <Text type="supporting" color="secondary">
            {showAsset && `${sweep.scope_name}. `}
            {outcome(sweep)}
          </Text>
        </li>
      ))}
    </ul>
  );
}
