import { Button } from "@astryxdesign/core/Button";
import { CheckboxInput } from "@astryxdesign/core/CheckboxInput";
import { Collapsible } from "@astryxdesign/core/Collapsible";
import { Text } from "@astryxdesign/core/Text";
import { useRef, useState } from "react";

import type { FindingSummary } from "../../types/api";
import { FINDING_STATUS_NAMES } from "../findings/status";
import { StatusForm } from "../findings/StatusForm";
import { StatusSection } from "../findings/StatusSection";
import { SeverityBadge } from "./SeverityBadge";

/** Evidence sits next to its explanation. Everything from a scan is shown as plain text. */
type DetailsProps = { finding: FindingSummary; onChanged: () => void; onReload: () => void };

function Details({ finding, onChanged, onReload }: DetailsProps) {
  // A dependency is about a whole file, so it has no line, commit or author.
  const isLine = finding.line > 0;
  const facts = [
    ["Where", isLine ? `${finding.path}, line ${finding.line}` : finding.path],
    // Only secrets come from a commit. Dependencies name an advisory instead.
    ...(finding.commit
      ? [
          ["Commit", finding.commit.slice(0, 12)],
          ["Author", finding.author ?? "Unknown"],
        ]
      : []),
    ...(isLine ? [["Rule", finding.rule_id]] : [["Advisory", finding.cve ?? finding.rule_id]]),
    ...(finding.cvss === null ? [] : [["CVSS Score", finding.cvss.toFixed(1)]]),
    ["Classification", [finding.cwe, finding.owasp].filter(Boolean).join(". ")],
    ["Proof", finding.proof_reason],
  ];
  return (
    <div className="flex min-w-0 flex-col gap-3 py-3">
      <Text as="p">{finding.explanation}</Text>
      <div className="flex min-w-0 flex-col gap-1">
        <Text weight="semibold">Evidence</Text>
        <code className="block overflow-x-auto whitespace-pre-wrap break-all rounded-md border border-border p-3 text-sm">
          {finding.evidence}
        </code>
        {finding.scanner.startsWith("secrets-") && (
          <Text type="supporting" color="secondary">
            The value itself is hidden and was not stored.
          </Text>
        )}
      </div>
      <dl className="flex flex-col gap-1">
        {facts.map(([term, value]) => (
          <div key={term} className="flex flex-wrap gap-x-3">
            <dt className="w-28">
              <Text color="secondary">{term}</Text>
            </dt>
            <dd className="min-w-0 flex-1">
              <Text wordBreak="break-all">{value}</Text>
            </dd>
          </div>
        ))}
      </dl>
      <div className="flex flex-col gap-1">
        <Text weight="semibold">How to Fix</Text>
        <Text as="p">{finding.guidance}</Text>
      </div>
      <StatusSection finding={finding} onChanged={onChanged} onReload={onReload} />
    </div>
  );
}

type Props = {
  findings: FindingSummary[];
  /** Called after a status change, so the caller can load the list again. */
  onChanged: () => void;
};

export function FindingList({ findings, onChanged }: Props) {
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
          <li key={finding.id} className="flex items-start gap-3 border-t border-border py-2">
            {finding.can_change && (
              <div className="pt-1">
                <CheckboxInput
                  label={`Select ${finding.title} in ${finding.path}`}
                  isLabelHidden
                  value={picked.has(finding.id)}
                  onChange={(on) => pick([finding.id], on)}
                />
              </div>
            )}
            <div className="min-w-0 flex-1">
              <Collapsible
                defaultIsOpen={false}
                trigger={
                  <span className="flex min-w-0 flex-wrap items-center gap-3 py-1 text-left">
                    <SeverityBadge severity={finding.severity} />
                    <Text weight="semibold">{finding.title}</Text>
                    <Text type="supporting" color="secondary" wordBreak="break-all">
                      {finding.asset_name}: {finding.path}
                      {finding.line > 0 && `:${finding.line}`}
                    </Text>
                    <Text type="supporting" color="secondary">
                      {finding.proof_status === "confirmed" ? "Confirmed" : "Unconfirmed"}.{" "}
                      {FINDING_STATUS_NAMES[finding.status]}
                    </Text>
                  </span>
                }
              >
                <Details
                  finding={finding}
                  onChanged={() => changed("Status saved.")}
                  onReload={() => changed("")}
                />
              </Collapsible>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
