import { Selector } from "@astryxdesign/core/Selector";

import { SEVERITY_NAMES } from "../sweeps/labels";
import { FINDING_STATUS_NAMES, type Filters } from "./status";

const CATEGORIES = { secrets: "Secrets", deps: "Dependencies", code: "Code" };

type Props = {
  value: Filters;
  onChange: (filters: Filters) => void;
  /** Left out where every finding belongs to one Asset. */
  assets?: { id: string; name: string }[];
};

function Filter({
  label,
  all,
  options,
  value,
  onPick,
}: {
  label: string;
  /** Says what is not being narrowed, since the label is not shown. */
  all: string;
  options: [string, string][];
  value: string;
  onPick: (value: string) => void;
}) {
  return (
    <div className="w-full sm:w-40">
      <Selector
        label={label}
        isLabelHidden
        size="sm"
        options={[["all", all], ...options].map(([key, name]) => ({ value: key!, label: name! }))}
        value={value || "all"}
        onChange={(next) => onPick(!next || next === "all" ? "" : next)}
      />
    </div>
  );
}

export function FindingFilters({ value, onChange, assets }: Props) {
  const set = (changes: Partial<Record<keyof Filters, string>>) =>
    onChange({ ...value, ...changes } as Filters);
  return (
    <div role="group" aria-label="Filter findings" className="grid grid-cols-2 gap-3 sm:flex sm:flex-wrap">
      <Filter
        label="Status"
        all="All Statuses"
        options={Object.entries(FINDING_STATUS_NAMES)}
        value={value.status}
        onPick={(status) => set({ status })}
      />
      <Filter
        label="Severity"
        all="All Severities"
        options={Object.entries(SEVERITY_NAMES)}
        value={value.severity}
        onPick={(severity) => set({ severity })}
      />
      <Filter
        label="Scan Type"
        all="All Scan Types"
        options={Object.entries(CATEGORIES)}
        value={value.category}
        onPick={(category) => set({ category })}
      />
      {assets && (
        <Filter
          label="Asset"
          all="All Assets"
          options={assets.map((asset) => [asset.id, asset.name])}
          value={value.asset_id}
          onPick={(asset_id) => set({ asset_id })}
        />
      )}
    </div>
  );
}
