import { Collapsible } from "@astryxdesign/core/Collapsible";
import { Text } from "@astryxdesign/core/Text";

import type { FindingSummary } from "../../types/api";
import { SeverityBadge } from "./SeverityBadge";

/** Evidence sits next to its explanation. Everything from a scan is shown as plain text. */
function Details({ finding }: { finding: FindingSummary }) {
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
    </div>
  );
}

export function FindingList({ findings }: { findings: FindingSummary[] }) {
  return (
    <ul className="flex w-full flex-col">
      {findings.map((finding) => (
        <li key={finding.id} className="border-t border-border py-2">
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
                  {finding.proof_status === "confirmed" ? "Confirmed" : "Unconfirmed"}
                </Text>
              </span>
            }
          >
            <Details finding={finding} />
          </Collapsible>
        </li>
      ))}
    </ul>
  );
}
