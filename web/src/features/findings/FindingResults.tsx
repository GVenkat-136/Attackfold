import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Text } from "@astryxdesign/core/Text";

import type { FindingSummary } from "../../types/api";
import { useResource } from "../api/useResource";
import { LoadError, Loading } from "../shell/States";
import { FindingList } from "../sweeps/FindingList";
import { query, type Filters } from "./status";

// Handled findings stay out of the way until asked for.
export const OPEN_ONLY: Filters = { status: "open", severity: "", category: "", asset_id: "" };

/** The Hub's findings that match the filters. Give it a new key to load again. */
export function FindingResults({ hubId, filters }: { hubId: string; filters: Filters }) {
  const findings = useResource<FindingSummary[]>(`/api/v1/hubs/${hubId}/findings?${query(filters)}`);
  if (!findings.result) return <Loading />;
  if (!findings.result.ok) return <LoadError {...findings.result} onRetry={() => void findings.reload()} />;
  const list = findings.result.data;
  const isDefault = filters.status === "open" && !filters.severity && !filters.category;
  return (
    <>
      {list.length === 500 && <Text>Showing the first 500 findings.</Text>}
      {list.length === 0 && (
        <EmptyState
          title={isDefault ? "No Open Findings" : "No Matching Findings"}
          description={
            isDefault
              ? "Change the Status filter to see handled ones. An Asset with no Sweep has not been checked."
              : "No findings match these filters. Change a filter to see more."
          }
        />
      )}
      {/* Always present, so its "saved" message survives the last row leaving. */}
      <FindingList findings={list} onChanged={() => void findings.reload()} />
    </>
  );
}
