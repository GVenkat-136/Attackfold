import { Button } from "@astryxdesign/core/Button";
import { CheckboxInput } from "@astryxdesign/core/CheckboxInput";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useRef, useState } from "react";

import type { FindingSummary } from "../../types/api";
import { FINDING_STATUS_NAMES } from "../findings/status";
import { StatusForm } from "../findings/StatusForm";
import { SeverityBadge } from "./SeverityBadge";

type Props = {
  findings: FindingSummary[];
  /** The Sweep being read, so the finding's page leads back to it. */
  sweepId: string;
  /** Called after a status change, so the caller can load the list again. */
  onChanged: () => void;
};

export function FindingList({ findings, sweepId, onChanged }: Props) {
  const [picked, setPicked] = useState<ReadonlySet<string>>(new Set());
  const [isEditing, setEditing] = useState(false);
  const [notice, setNotice] = useState("");
  const status = useRef<HTMLDivElement>(null);
  const changeable = findings.filter((finding) => finding.can_change);
  const selected = changeable.filter((finding) => picked.has(finding.id));

  function pick(ids: string[], on: boolean) {
    const next = new Set(picked);
    ids.forEach((id) => (on ? next.add(id) : next.delete(id)));
    setPicked(next);
    setNotice("");
  }

  function changed(message: string) {
    setEditing(false);
    setPicked(new Set());
    setNotice(message);
    // The row may leave the list with its button, so focus moves to the message.
    status.current?.focus();
    onChanged();
  }

  return (
    <div className="flex w-full flex-col gap-2">
      <div ref={status} role="status" tabIndex={-1}>
        {notice && <Text>{notice}</Text>}
      </div>
      {changeable.length > 0 && (
        <div className="flex flex-wrap items-center gap-3">
          <CheckboxInput
            label="Select All"
            value={selected.length === 0 ? false : selected.length === changeable.length || "indeterminate"}
            onChange={(on) => pick(changeable.map((finding) => finding.id), on)}
          />
          {selected.length > 0 && !isEditing && (
            <>
              <Text>Selected: {selected.length}</Text>
              <Button label="Change Status" onClick={() => setEditing(true)} />
            </>
          )}
        </div>
      )}
      {isEditing && selected.length > 0 && (
        <StatusForm
          findings={selected}
          onDone={() => changed("Status saved.")}
          onCancel={() => setEditing(false)}
          onReload={() => changed("")}
        />
      )}
      <ul className="flex w-full flex-col">
        {findings.map((finding) => (
          <li
            key={finding.id}
            className="flex items-start gap-3 lg:items-center border-t border-border px-2 py-3 transition-colors hover:bg-accent-muted"
          >
            {finding.can_change && (
              <CheckboxInput
                label={`Select ${finding.title} in ${finding.path}`}
                isLabelHidden
                value={picked.has(finding.id)}
                onChange={(on) => pick([finding.id], on)}
              />
            )}
            <div className="grid min-w-0 flex-1 gap-1 lg:grid-cols-[5.5rem_minmax(0,1fr)_8rem_6rem] lg:items-center lg:gap-4">
              <div>
                <SeverityBadge severity={finding.severity} />
              </div>
              <div className="flex min-w-0 flex-col">
                <Link href={`/sweeps/${sweepId}/findings/${finding.id}`} weight="semibold">
                  {finding.title}
                </Link>
                <Text type="supporting" color="secondary" wordBreak="break-all">
                  {finding.asset_name}: {finding.path}
                  {finding.line > 0 && `:${finding.line}`}
                </Text>
              </div>
              <Text type="supporting" color="secondary">
                {finding.proof_status === "confirmed" ? "Confirmed" : "Unconfirmed"}
              </Text>
              <Text type="supporting" color="secondary">
                {FINDING_STATUS_NAMES[finding.status]}
              </Text>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
