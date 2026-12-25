import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import type { ActivityEntry } from "../../types/api";

const day = (at: string) => new Date(at).toLocaleDateString(undefined, { dateStyle: "full" });
const time = (at: string) => new Date(at).toLocaleTimeString(undefined, { timeStyle: "short" });

export function ActivityPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const activity = useResource<ActivityEntry[]>(`/api/v1/hubs/${hubId}/activity`);

  if (!activity.result) return <Loading />;
  if (!activity.result.ok) return <LoadError {...activity.result} onRetry={() => void activity.reload()} />;
  const entries = activity.result.data;
  // Newest first, gathered under the day it happened.
  const days = [...new Set(entries.map((entry) => day(entry.at)))];

  return (
    <>
      <PageHeader
        title="Activity"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Activity" }]}
        meta={
          <Text color="secondary">
            {hub?.role === "owner" ? "Everything in this Hub." : "What happened in your Scopes."}
          </Text>
        }
      />
      {entries.length === 0 && (
        <EmptyState title="No Activity Yet" description="Sweeps, changes and decisions appear here." />
      )}
      {entries.length === 100 && <Text>Showing the latest 100 entries.</Text>}
      {days.map((name) => (
        <section key={name} aria-label={name} className="flex flex-col">
          <Text weight="semibold">{name}</Text>
          <ul className="flex flex-col">
            {entries
              .filter((entry) => day(entry.at) === name)
              .map((entry, at) => (
                <li key={at} className="flex gap-4 border-t border-border py-3">
                  <span className="w-20 shrink-0">
                    <Text type="supporting" color="secondary">
                      {time(entry.at)}
                    </Text>
                  </span>
                  <div className="flex min-w-0 flex-col">
                    {entry.link ? (
                      <Link href={entry.link}>{entry.message}</Link>
                    ) : (
                      <Text wordBreak="break-word">{entry.message}</Text>
                    )}
                    <Text type="supporting" color="secondary">
                      {entry.actor}
                    </Text>
                  </div>
                </li>
              ))}
          </ul>
        </section>
      ))}
    </>
  );
}
