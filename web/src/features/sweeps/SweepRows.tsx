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
        <li
          key={sweep.id}
          className="grid gap-1 border-t border-border px-3 py-2 first:border-t-0 transition-colors hover:bg-accent-muted md:grid-cols-[minmax(0,1.5fr)_minmax(0,2fr)_6rem] md:items-center md:gap-4"
        >
          <Link href={`/sweeps/${sweep.id}`}>
            {showAsset && `${sweep.asset_name}, `}
            {versionName(sweep.version)}, {when(sweep.created_at)}
          </Link>
          <Text type="supporting" color="secondary">
            {showAsset && `${sweep.scope_name}. `}
            {outcome(sweep)}
          </Text>
          <div className="md:text-right">
            <Text color="secondary">{STATUS_NAMES[sweep.status]}</Text>
          </div>
        </li>
      ))}
    </ul>
  );
}
