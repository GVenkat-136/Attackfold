import { Button } from "@astryxdesign/core/Button";
import { CheckboxInput } from "@astryxdesign/core/CheckboxInput";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Link } from "@astryxdesign/core/Link";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { TextInput } from "@astryxdesign/core/TextInput";
import { Download } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { useResource } from "../../features/api/useResource";
import { Facts } from "../../features/shell/Facts";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import { versionName } from "../../features/sweeps/labels";
import { SeverityBadge } from "../../features/sweeps/SeverityBadge";
import { when } from "../../features/sweeps/SweepRows";
import type { Component, Inventory } from "../../types/api";

const PAGE = 100;
const COLUMNS =
  "lg:grid lg:grid-cols-[minmax(0,1.6fr)_minmax(0,0.8fr)_minmax(0,1.2fr)_minmax(0,2fr)] lg:items-start lg:gap-4";
const HEADINGS = ["Component", "License", "Found In", "Vulnerabilities"];

function Row({ component, sweepId }: { component: Component; sweepId: string }) {
  const open = component.vulnerabilities.filter((item) => item.status === "open");
  const handled = component.vulnerabilities.length - open.length;
  return (
    <li className={`flex flex-col gap-2 border-b border-border px-3 py-3 ${COLUMNS}`}>
      <div className="flex min-w-0 flex-col">
        <Text weight="semibold" wordBreak="break-all">
          {component.name}
        </Text>
        <Text type="supporting" color="secondary">
          {[component.version, component.ecosystem].filter(Boolean).join(", ")}
        </Text>
      </div>
      <Text color={component.licenses.length ? "primary" : "secondary"}>
        <span className="lg:hidden">License: </span>
        {component.licenses.join(", ") || "Not stated"}
      </Text>
      <Text type="supporting" color="secondary" wordBreak="break-all">
        <span className="lg:hidden">Found in: </span>
        {component.files.join(", ")}
      </Text>
      <div className="flex min-w-0 flex-col gap-1">
        {open.length === 0 && <Text color="secondary">None open</Text>}
        {open.map((item) => (
          <span key={item.finding_id} className="flex flex-wrap items-center gap-2">
            <SeverityBadge severity={item.severity} />
            <Link href={`/sweeps/${sweepId}/sbom/findings/${item.finding_id}`}>{item.advisory}</Link>
          </span>
        ))}
        {handled > 0 && (
          <Text type="supporting" color="secondary">
            {handled} already handled
          </Text>
        )}
      </div>
    </li>
  );
}

/** Every package a Sweep found the repository to be built from. */
export function SbomPage() {
  const sweepId = encodeURIComponent(useParams().sweepId ?? "");
  const inventory = useResource<Inventory>(`/api/v1/sweeps/${sweepId}/components`);
  const { me } = useWorkspace();
  const [search, setSearch] = useState("");
  const [ecosystem, setEcosystem] = useState("all");
  const [onlyVulnerable, setOnlyVulnerable] = useState(false);
  const [limit, setLimit] = useState(PAGE);
  useShowHub(inventory.result?.ok ? inventory.result.data.hub_id : null);

  if (!inventory.result) return <Loading />;
  if (!inventory.result.ok) return <LoadError {...inventory.result} onRetry={() => void inventory.reload()} />;
  const detail = inventory.result.data;
  const all = detail.components;
  const vulnerable = all.filter((item) => item.vulnerabilities.some((v) => v.status === "open"));
  const ecosystems = [...new Set(all.map((item) => item.ecosystem).filter(Boolean))].sort();
  const wanted = search.trim().toLowerCase();
  const shown = (onlyVulnerable ? vulnerable : all).filter(
    (item) =>
      (ecosystem === "all" || item.ecosystem === ecosystem) &&
      `${item.name} ${item.version} ${item.licenses.join(" ")}`.toLowerCase().includes(wanted),
  );

  return (
    <>
      <PageHeader
        title="SBOM Inventory"
        crumbs={[
          { label: me.hubs.find((h) => h.id === detail.hub_id)?.name ?? "Hub", href: `/hubs/${detail.hub_id}` },
          { label: detail.scope_name, href: `/scopes/${detail.scope_id}` },
          { label: detail.asset_name, href: `/assets/${detail.asset_id}?tab=sweeps` },
          { label: "Sweep", href: `/sweeps/${detail.sweep_id}` },
          { label: "SBOM" },
        ]}
        actions={
          detail.available && (
            // A plain anchor, not the router: the server answers with a download.
            <a className="flex items-center gap-2 underline" href={`/api/v1/sweeps/${detail.sweep_id}/sbom`} download>
              <Download aria-hidden="true" size={16} />
              Download CycloneDX
            </a>
          )
        }
      >
        <Facts
          label="Inventory summary"
          items={[
            ["Asset", detail.asset_name],
            ["Version", versionName(detail.version)],
            ["Commit", detail.commit?.slice(0, 12)],
            ["Swept", when(detail.created_at)],
            ["Components", detail.available && String(all.length)],
            ["Vulnerable", detail.available && String(vulnerable.length)],
          ]}
        />
      </PageHeader>
      {!detail.available ? (
        <EmptyState
          title="No SBOM for This Sweep"
          description="The dependency scan did not run or did not finish. Nothing is known about its components."
        />
      ) : all.length === 0 ? (
        <EmptyState
          title="No Components Listed"
          description="No package files the scanner reads were found. Java archives are not analyzed."
        />
      ) : (
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <div className="w-full sm:w-72">
              <TextInput label="Search Components" isLabelHidden placeholder="Search Components" value={search} onChange={setSearch} />
            </div>
            <div className="w-full sm:w-44">
              <Selector
                label="Type"
                isLabelHidden
                options={[{ value: "all", label: "All Types" }, ...ecosystems.map((name) => ({ value: name, label: name }))]}
                value={ecosystem}
                onChange={(next) => setEcosystem(next ?? "all")}
              />
            </div>
            <CheckboxInput label="Vulnerable Only" value={onlyVulnerable} onChange={setOnlyVulnerable} />
          </div>
          {detail.truncated && <Text>This list was too long to show in full. Download it to see the rest.</Text>}
          {shown.length === 0 ? (
            <Text as="p">No components match.</Text>
          ) : (
            <div className="flex flex-col">
              <div aria-hidden="true" className={`hidden border-b border-border px-3 pb-2 ${COLUMNS}`}>
                {HEADINGS.map((heading) => (
                  <Text key={heading} type="supporting" color="secondary" weight="semibold">
                    {heading}
                  </Text>
                ))}
              </div>
              <ul className="flex flex-col">
                {shown.slice(0, limit).map((item) => (
                  <Row key={`${item.name}@${item.version}@${item.files.join()}`} component={item} sweepId={detail.sweep_id} />
                ))}
              </ul>
            </div>
          )}
          {shown.length > limit && (
            <div>
              <Button label={`Show More (${shown.length - limit} left)`} onClick={() => setLimit(limit + PAGE)} />
            </div>
          )}
          <Text type="supporting" color="secondary">
            "None open" means the scanner knows of no open advisory, not that a package is safe. Java archives are not analyzed.
          </Text>
        </div>
      )}
    </>
  );
}
