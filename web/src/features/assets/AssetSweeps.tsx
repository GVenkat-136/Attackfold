import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import type { AssetDetail } from "../../types/api";
import { SCANNABLE } from "../sweeps/labels";
import { SweepPanel } from "../sweeps/SweepPanel";
import { placeText } from "./assetOptions";

/** The Sweeps of each repository of an Asset. Only repositories can be scanned today. */
type Props = { asset: AssetDetail; slot: HTMLElement | null; onSweepEnd: () => void };

export function AssetSweeps({ asset, slot, onSweepEnd }: Props) {
  const [repositoryId, setRepositoryId] = useState<string | null>(null);
  const repositories = asset.targets.filter((target) => target.type === "repository");
  const repository = repositories.find((item) => item.id === repositoryId) ?? repositories[0];
  const canScan = repository?.scan_types.some((type) => SCANNABLE.includes(type));

  const chooser = repositories.length > 1 && repository && (
    <div className="w-full sm:w-64">
      <Selector
        label="Repository"
        isLabelHidden
        options={repositories.map((item) => ({
          value: item.id,
          label: [item.address, item.branch, placeText(item)].filter(Boolean).join(", "),
        }))}
        value={repository.id}
        onChange={(id) => setRepositoryId(id)}
      />
    </div>
  );

  if (!repository || !canScan) {
    return (
      <div className="flex flex-col gap-4">
        {chooser}
        <Text as="p">
          {repository
            ? "No scan that works today is selected for this repository. Edit the target to add one."
            : "Not scanned. Add a repository to run a Sweep. Live targets cannot be scanned yet."}
        </Text>
      </div>
    );
  }
  return (
    <SweepPanel
      key={repository.id}
      assetId={asset.id}
      targetId={repository.id}
      branch={repository.branch}
      canRun={asset.can_manage}
      slot={slot}
      onSweepEnd={onSweepEnd}
      chooser={chooser}
    />
  );
}
