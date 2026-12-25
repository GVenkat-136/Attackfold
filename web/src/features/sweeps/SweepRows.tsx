import { Link } from "@astryxdesign/core/Link";
import { pixel, proportional, Table } from "@astryxdesign/core/Table";
import { Text } from "@astryxdesign/core/Text";

import type { Severity, SweepSummary } from "../../types/api";
import { SEVERITY_NAMES, STATUS_NAMES, versionName } from "./labels";
import { SeverityBadge } from "./SeverityBadge";

export const when = (iso: string) =>
  new Date(iso).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" });

// From the request to the result, so it includes any time spent waiting.
export function duration(from: string, to: string) {
  const seconds = Math.max(0, Math.round((Date.parse(to) - Date.parse(from)) / 1000));
  return seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

/** A count of nothing, no result yet and a failed run must never read the same. */
function findings(sweep: SweepSummary) {
  if (sweep.finding_count > 0) return String(sweep.finding_count);
  if (sweep.status === "finished") return "None found";
  return sweep.status === "failed" ? "No result" : "Not ready";
}

function Severities({ sweep }: { sweep: SweepSummary }) {
  const found = (Object.keys(SEVERITY_NAMES) as Severity[]).filter((name) => sweep.severities[name] > 0);
  if (found.length === 0) return <Text color="secondary">-</Text>;
  return (
    <span className="flex flex-wrap gap-x-3 gap-y-1">
      {found.map((severity) => (
        <span key={severity} className="flex items-center gap-1">
          <SeverityBadge severity={severity} />
          <Text>{sweep.severities[severity]}</Text>
        </span>
      ))}
    </span>
  );
}

type Row = SweepSummary & Record<string, unknown>;

export function SweepRows({ sweeps, showAsset }: { sweeps: SweepSummary[]; showAsset?: boolean }) {
  return (
    <Table<Row>
      data={sweeps as Row[]}
      idKey="id"
      hasHover
      columns={[
        {
          key: "created_at",
          header: "Sweep",
          width: pixel(180),
          renderCell: (sweep) => <Link href={`/sweeps/${sweep.id}`}>{when(sweep.created_at)}</Link>,
        },
        ...(showAsset
          ? [
              {
                key: "asset_name",
                header: "Asset",
                width: proportional(1, { minWidth: 160 }),
                renderCell: (sweep: Row) => (
                  <span className="flex flex-col">
                    <Text>{sweep.asset_name}</Text>
                    <Text type="supporting" color="secondary">
                      {sweep.scope_name}
                    </Text>
                  </span>
                ),
              },
            ]
          : []),
        {
          key: "version",
          header: "Version",
          width: proportional(1, { minWidth: 130 }),
          renderCell: (sweep) => (
            <span className="flex flex-col">
              <Text wordBreak="break-word">{versionName(sweep.version)}</Text>
              {sweep.commit && (
                <Text type="supporting" color="secondary">
                  {sweep.commit.slice(0, 12)}
                </Text>
              )}
            </span>
          ),
        },
        { key: "status", header: "Status", width: pixel(100), renderCell: (sweep) => <Text>{STATUS_NAMES[sweep.status]}</Text> },
        { key: "finding_count", header: "Findings", width: pixel(90), renderCell: (sweep) => <Text>{findings(sweep)}</Text> },
        { key: "severities", header: "By Severity", width: proportional(2, { minWidth: 330 }), renderCell: (sweep) => <Severities sweep={sweep} /> },
        {
          key: "finished_at",
          header: "Duration",
          width: pixel(90),
          renderCell: (sweep) => (
            <Text>{sweep.finished_at ? duration(sweep.created_at, sweep.finished_at) : "-"}</Text>
          ),
        },
        { key: "requested_by", header: "Requested By", width: proportional(1, { minWidth: 120 }), renderCell: (sweep) => <Text>{sweep.requested_by}</Text> },
      ]}
    />
  );
}
