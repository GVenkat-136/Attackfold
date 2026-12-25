import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { IconButton } from "@astryxdesign/core/IconButton";
import { Link } from "@astryxdesign/core/Link";
import { Tab, TabList } from "@astryxdesign/core/TabList";
import { Text } from "@astryxdesign/core/Text";
import { Pencil, Trash2 } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { ENVIRONMENT_NAMES } from "../../features/assets/assetOptions";
import { AssetFindings } from "../../features/assets/AssetFindings";
import { AssetSweeps } from "../../features/assets/AssetSweeps";
import { ProfileForm } from "../../features/assets/ProfileForm";
import { TargetSection } from "../../features/assets/TargetSection";
import { CATEGORY_NAMES } from "../../features/assets/targetOptions";
import { Facts } from "../../features/shell/Facts";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useShowHub, useWorkspace } from "../../features/shell/workspace";
import type { AssetDetail } from "../../types/api";

export function AssetPage() {
  const assetId = encodeURIComponent(useParams().assetId ?? "");
  const asset = useResource<AssetDetail>(`/api/v1/assets/${assetId}`);
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [isEditing, setEditing] = useState(false);
  const [isDeleting, setDeleting] = useState(false);
  const [slot, setSlot] = useState<HTMLElement | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Goes up when a Sweep ends, so the findings below load again.
  const [swept, setSwept] = useState(0);

  useShowHub(asset.result?.ok ? asset.result.data.hub_id : null);
  const { me } = useWorkspace();

  if (!asset.result) return <Loading />;
  if (!asset.result.ok) return <LoadError {...asset.result} onRetry={() => void asset.reload()} />;
  const detail = asset.result.data;
  // Findings sit under Sweeps, so an older "findings" address lands there too.
  const tab = (params.get("tab") ?? "targets") === "targets" ? "targets" : "sweeps";
  const hasRepository = detail.targets.some((target) => target.type === "repository");
  const hasLive = detail.targets.some((target) => target.type !== "repository");

  async function remove() {
    const result = await request(`/api/v1/assets/${assetId}`, "DELETE");
    setDeleting(false);
    if (result.ok) void navigate(`/scopes/${detail.scope_id}`);
    else setError(result.message);
  }

  return (
    <>
      <PageHeader
        title={detail.name}
        crumbs={[
          {
            label: me.hubs.find((item) => item.id === detail.hub_id)?.name ?? "Hub",
            href: `/hubs/${detail.hub_id}`,
          },
          { label: detail.scope_name, href: `/scopes/${detail.scope_id}` },
          { label: detail.name },
        ]}
        meta={
          detail.description && (
            <Text as="p" color="secondary" wordBreak="break-word">
              {detail.description}
            </Text>
          )
        }
        actions={
          <>
            {/* The open tab puts its own controls here, so it needs no band of its own. */}
            <div ref={setSlot} className="flex flex-wrap items-center gap-2 empty:hidden" />
            {detail.can_manage && !isEditing && (
            <>
              <IconButton
                label="Edit Asset"
                tooltip="Edit Asset"
                icon={<Pencil aria-hidden="true" size={18} />}
                onClick={() => setEditing(true)}
              />
              <IconButton
                label="Delete Asset"
                tooltip="Delete Asset"
                variant="ghost"
                icon={<Trash2 aria-hidden="true" size={18} />}
                onClick={() => setDeleting(true)}
              />
            </>
            )}
          </>
        }
      >
        {/* The tabs end on the header's own line, so they need no divider. */}
        <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
        <Facts
          label="Asset details"
          items={[
            ["Category", CATEGORY_NAMES[detail.category]],
            ["Scope", <Link href={`/scopes/${detail.scope_id}`}>{detail.scope_name}</Link>],
            ["Targets", String(detail.targets.length)],
            [
              "Environments",
              [...new Set(detail.targets.flatMap((t) => (t.environment ? [ENVIRONMENT_NAMES[t.environment]] : [])))].join(", "),
            ],
          ]}
        />
        <div className="-mb-3">
          {/* Kept in the address, so a reload or a shared link opens the same tab. */}
          <TabList value={tab} onChange={(next) => setParams({ tab: next }, { replace: true })}>
            <Tab value="targets" label="Targets" />
            <Tab value="sweeps" label="Sweeps" />
          </TabList>
        </div>
        </div>
      </PageHeader>
      {error && <Banner status="error" role="alert" title={error} />}
      {isEditing && (
        <ProfileForm
          asset={detail}
          onSaved={async () => {
            await asset.reload();
            setEditing(false);
          }}
          onCancel={() => setEditing(false)}
        />
      )}
      {tab === "targets" && <TargetSection asset={detail} onChange={asset.reload} slot={slot} />}
      {tab === "sweeps" && (
        <>
          <AssetSweeps asset={detail} slot={slot} onSweepEnd={() => setSwept((count) => count + 1)} />
          {hasRepository && (
            <AssetFindings
              hubId={detail.hub_id}
              assetId={detail.id}
              version={swept}
              // An empty list must not read as "safe".
              note={hasLive ? "Live targets are not scanned yet, so they may not be safe." : undefined}
            />
          )}
        </>
      )}
      <AlertDialog
        isOpen={isDeleting}
        onOpenChange={setDeleting}
        title="Delete Asset?"
        description={`${detail.name}, its Sweeps and its findings will be removed. This cannot be undone.`}
        actionLabel="Delete Asset"
        onAction={() => void remove()}
      />
    </>
  );
}
