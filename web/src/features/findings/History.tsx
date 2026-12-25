import { Text } from "@astryxdesign/core/Text";

import type { FindingEventView } from "../../types/api";
import { useResource } from "../api/useResource";
import { when } from "../sweeps/SweepRows";
import { FINDING_STATUS_NAMES } from "./status";

export function History({ findingId }: { findingId: string }) {
  const events = useResource<FindingEventView[]>(`/api/v1/findings/${findingId}/events`);
  if (!events.result) return <Text color="secondary">Loading history</Text>;
  if (!events.result.ok) return <Text role="alert">{events.result.message}</Text>;
  if (events.result.data.length === 0) return <Text color="secondary">No status changes yet.</Text>;
  return (
    <ol className="flex flex-col gap-2">
      {events.result.data.map((event) => (
        <li key={`${event.at}-${event.to_status}`} className="flex flex-col">
          <Text>
            {FINDING_STATUS_NAMES[event.from_status]} to {FINDING_STATUS_NAMES[event.to_status]}.{" "}
            {event.by}, {when(event.at)}
          </Text>
          {event.reason && (
            <Text color="secondary" wordBreak="break-word">
              {event.reason}
            </Text>
          )}
        </li>
      ))}
    </ol>
  );
}
