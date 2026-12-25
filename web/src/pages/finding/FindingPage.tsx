import { Banner } from "@astryxdesign/core/Banner";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { useId, type ReactNode } from "react";
import { useLocation, useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { FINDING_STATUS_NAMES } from "../../features/findings/status";
import { StatusSection } from "../../features/findings/StatusSection";
import { Facts } from "../../features/shell/Facts";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import { versionName } from "../../features/sweeps/labels";
import { SeverityBadge } from "../../features/sweeps/SeverityBadge";
import { when } from "../../features/sweeps/SweepRows";
import type { FindingDetail, SeenIn } from "../../types/api";

type PartProps = { title: string; className?: string; children: ReactNode };

function Part({ title, className = "", children }: PartProps) {
  const id = useId();
  return (
    <section aria-labelledby={id} className={`flex min-w-0 flex-col gap-2 border-t border-border pt-4 ${className}`}>
      <Heading level={2} id={id}>
        {title}
      </Heading>
      {children}
    </section>
  );
}

function Terms({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl className="flex flex-col gap-2">
      {items
        .filter(([, value]) => value)
        .map(([term, value]) => (
          <div key={term} className="flex flex-wrap gap-x-3">
            <dt className="w-24">
              <Text color="secondary">{term}</Text>
            </dt>
            <dd className="min-w-0 flex-1">
              <Text wordBreak="break-all">{value}</Text>
            </dd>
          </div>
        ))}
    </dl>
  );
}

const seen = (at: SeenIn | null) =>
  at && (
    <Link href={`/sweeps/${at.sweep_id}`}>
      {versionName(at.version)}, {when(at.at)}
    </Link>
  );

/** One vulnerability in full. Everything from a scan is shown as plain text. */
export function FindingPage() {
  const params = useParams();
  const findingId = encodeURIComponent(params.findingId ?? "");
  const sweepId = encodeURIComponent(params.sweepId ?? "");
  const fromSbom = useLocation().pathname.includes("/sbom/");
  const finding = useResource<FindingDetail>(`/api/v1/findings/${findingId}`);
  const { me } = useWorkspace();
  useShowHub(finding.result?.ok ? finding.result.data.hub_id : null);

  if (!finding.result) return <Loading />;
  if (!finding.result.ok) return <LoadError {...finding.result} onRetry={() => void finding.reload()} />;
  const detail = finding.result.data;
  // A dependency is about a whole file, so it has no line, commit or author.
  const isLine = detail.line > 0;

  return (
    <>
      <PageHeader
        title={detail.title}
        crumbs={[
          { label: me.hubs.find((h) => h.id === detail.hub_id)?.name ?? "Hub", href: `/hubs/${detail.hub_id}` },
          { label: detail.scope_name, href: `/scopes/${detail.scope_id}` },
          { label: detail.asset_name, href: `/assets/${detail.asset_id}?tab=sweeps` },
          { label: "Sweep", href: `/sweeps/${sweepId}` },
          ...(fromSbom ? [{ label: "SBOM", href: `/sweeps/${sweepId}/sbom` }] : []),
          { label: "Finding" },
        ]}
        badge={<SeverityBadge severity={detail.severity} />}
      >
        <Facts
          label="Finding summary"
          items={[
            ["Status", FINDING_STATUS_NAMES[detail.status]],
            ["Proof", detail.proof_status === "confirmed" ? "Confirmed" : "Unconfirmed"],
            ["Asset", <Link href={`/assets/${detail.asset_id}`}>{detail.asset_name}</Link>],
          ]}
        />
      </PageHeader>
      {!detail.is_current && (
        <Banner
          status="warning"
          title="This target has a new address"
          description="This was found at the old one. It is kept as history and cannot be changed."
        />
      )}
      {/* In the order the UX document sets; pairs sit side by side on wide screens. */}
      <div className="grid items-start gap-x-10 gap-y-5 lg:grid-cols-2">
        <Part title="What Was Found" className="border-t-0 pt-0 lg:col-span-2">
          <Text as="p" wordBreak="break-word">
            {detail.explanation}
          </Text>
        </Part>
        <Part title="Evidence" className="lg:col-span-2">
          <code className="block overflow-x-auto whitespace-pre-wrap break-all rounded-md border border-border p-3 text-sm">
            {detail.evidence}
          </code>
          {detail.scanner.startsWith("secrets-") && (
            <Text type="supporting" color="secondary">
              The value itself is hidden and was not stored.
            </Text>
          )}
          <Text type="supporting" color="secondary">
            {detail.proof_reason}
          </Text>
        </Part>
        <Part title="Where">
          <Terms
            items={[
              ["File", isLine ? `${detail.path}, line ${detail.line}` : detail.path],
              ["Target", detail.target],
              ["Commit", detail.commit?.slice(0, 12)],
              ["Author", detail.commit && (detail.author ?? "Unknown")],
              ["Committed", detail.committed_at && when(detail.committed_at)],
            ]}
          />
        </Part>
        <Part title="Classification">
          <Terms
            items={[
              [isLine ? "Rule" : "Advisory", isLine ? detail.rule_id : (detail.cve ?? detail.rule_id)],
              ["OWASP", detail.owasp],
              ["CWE", detail.cwe],
              ["CVE", isLine ? detail.cve : null],
              ["CVSS Score", detail.cvss?.toFixed(1)],
            ]}
          />
        </Part>
        <Part title="How to Fix">
          <Text as="p" wordBreak="break-word">
            {detail.guidance}
          </Text>
        </Part>
        <Part title="History">
          <Terms
            items={[
              ["First Seen", seen(detail.first_seen)],
              ["Last Seen", seen(detail.last_seen)],
            ]}
          />
          <StatusSection finding={detail} onChanged={() => void finding.reload()} onReload={() => void finding.reload()} />
        </Part>
      </div>
    </>
  );
}
