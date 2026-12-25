import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Heading } from "@astryxdesign/core/Heading";
import { IconButton } from "@astryxdesign/core/IconButton";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";
import { TextInput } from "@astryxdesign/core/TextInput";
import { ArrowRight, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";

import type { AssetSummary, HubAsset } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { IconTile } from "../shell/icons";
import { LoadError, Loading } from "../shell/States";
import { STATUS_NAMES } from "../sweeps/labels";
import { when } from "../sweeps/SweepRows";
import { placeText, PROOF_NAMES } from "./assetOptions";
import { OpenFindings } from "./OpenFindings";
import { CATEGORY_ICONS, CATEGORY_NAMES, targetSummary } from "./targetOptions";

// The header and every row share these, so the columns line up.
const COLUMNS =
  "xl:grid xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1.3fr)_minmax(0,1.2fr)_5rem] xl:items-center xl:gap-4";
const HEADINGS = ["Asset", "Environment", "Open Findings", "Last Sweep"];

/** Names a value where the column headings are not shown. */
function CellLabel({ text }: { text: string }) {
  return (
    <span className="xl:sr-only">
      <Text type="supporting" color="secondary">
        {text}
      </Text>
    </span>
  );
}

type Props = { hubId: string; scopeId: string; canManage: boolean };

export function AssetList({ hubId, scopeId, canManage }: Props) {
  const assets = useResource<AssetSummary[]>(`/api/v1/scopes/${scopeId}/assets`);
  // What the Sweeps found, which the Hub's list already works out.
  const results = useResource<HubAsset[]>(`/api/v1/hubs/${hubId}/assets`);
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [removing, setRemoving] = useState<AssetSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  if (!assets.result) return <Loading />;
  if (!assets.result.ok) return <LoadError {...assets.result} onRetry={() => void assets.reload()} />;
  const list = assets.result.data;
  const found = new Map(results.result?.ok ? results.result.data.map((item) => [item.id, item]) : []);
  // Unknown must never read as "never scanned".
  const unknown = results.result && !results.result.ok ? "Could not load" : "Loading";
  const wanted = search.trim().toLowerCase();
  const shown = list.filter((asset) =>
    `${asset.name} ${asset.target} ${CATEGORY_NAMES[asset.category]}`.toLowerCase().includes(wanted),
  );

  async function remove(asset: AssetSummary) {
    const result = await request(`/api/v1/assets/${asset.id}`, "DELETE");
    setRemoving(null);
    setError(result.ok ? null : result.message);
    if (result.ok) await Promise.all([assets.reload(), results.reload()]);
  }

  const addButton = (
    <Button
      label="Add Asset"
      variant="primary"
      icon={<Plus aria-hidden="true" size={18} />} onClick={() => void navigate(`/scopes/${scopeId}/assets/new`)} />
  );

  return (
    <section aria-labelledby="assets-heading" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-baseline gap-2">
          <Heading level={2} id="assets-heading">
            Assets
          </Heading>
          <Text color="secondary">{list.length}</Text>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {list.length > 5 && (
            <TextInput label="Search Assets" isLabelHidden placeholder="Search Assets" value={search} onChange={setSearch} />
          )}
          {canManage && list.length > 0 && addButton}
        </div>
      </div>
      {error && <Banner status="error" role="alert" title={error} />}
      {list.length === 0 && (
        <EmptyState
          title="No Assets Yet"
          description={
            canManage
              ? "An Asset is one system, such as a web app and the repository behind it."
              : "An Owner or Operator of this Scope can add Assets."
          }
          actions={canManage ? addButton : undefined}
        />
      )}
      {list.length > 0 && shown.length === 0 && <Text as="p">No Assets match your search.</Text>}
      {shown.length > 0 && (
        <div className="flex flex-col">
          <div aria-hidden="true" className={`hidden border-b border-border px-3 pb-2 ${COLUMNS}`}>
            {HEADINGS.map((heading) => (
              <Text key={heading} type="supporting" color="secondary" weight="semibold">
                {heading}
              </Text>
            ))}
          </div>
          <ul className="flex flex-col">
            {shown.map((asset) => {
              const result = found.get(asset.id);
              return (
                <li
                  key={asset.id}
                  className={`relative flex flex-col gap-3 border-b border-border px-3 py-4 transition-colors hover:bg-accent-muted ${COLUMNS}`}
                >
                  <div className="flex min-w-0 items-center gap-3 pr-20 xl:pr-0">
                    <IconTile name={CATEGORY_ICONS[asset.category]} />
                    <div className="flex min-w-0 flex-col">
                      <Link href={`/assets/${asset.id}`} weight="semibold">
                        {asset.name}
                      </Link>
                      <Text type="supporting" color="secondary" wordBreak="break-all">
                        {CATEGORY_NAMES[asset.category]}. {targetSummary(asset)}
                      </Text>
                    </div>
                  </div>
                  <div className="flex flex-col">
                    <CellLabel text="Environment" />
                    <Text color={placeText(asset) ? "primary" : "secondary"}>{placeText(asset) || "Not set"}</Text>
                    {asset.verification_status && (
                      <Text type="supporting" color="secondary">
                        Ownership: {PROOF_NAMES[asset.verification_status]}
                      </Text>
                    )}
                  </div>
                  <div className="flex flex-col">
                    <CellLabel text="Open Findings" />
                    {result ? <OpenFindings asset={result} /> : <Text color="secondary">{unknown}</Text>}
                  </div>
                  <div className="flex flex-col">
                    <CellLabel text="Last Sweep" />
                    {result?.last_sweep_id && result.last_sweep_status && result.last_sweep_at ? (
                      <div className="flex flex-col">
                        <Link href={`/sweeps/${result.last_sweep_id}`}>{STATUS_NAMES[result.last_sweep_status]}</Link>
                        <Text type="supporting" color="secondary">
                          {when(result.last_sweep_at)}
                        </Text>
                      </div>
                    ) : (
                      <Text color="secondary">{result ? "No Sweeps" : unknown}</Text>
                    )}
                  </div>
                  <div className="absolute right-2 top-3 flex gap-1 xl:static xl:justify-end">
                    <IconButton
                      label={`Open ${asset.name}`}
                      tooltip="Open Asset"
                      variant="ghost"
                      icon={<ArrowRight aria-hidden="true" size={18} />}
                      href={`/assets/${asset.id}`}
                    />
                    {canManage && (
                      <IconButton
                        label={`Delete ${asset.name}`}
                        tooltip="Delete Asset"
                        variant="ghost"
                        icon={<Trash2 aria-hidden="true" size={18} />}
                        onClick={() => setRemoving(asset)}
                      />
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      )}
      <AlertDialog
        isOpen={removing !== null}
        onOpenChange={(isOpen) => !isOpen && setRemoving(null)}
        title="Delete Asset?"
        description={`${removing?.name}, its Sweeps and its findings will be removed. This cannot be undone.`}
        actionLabel="Delete Asset"
        onAction={() => removing && void remove(removing)}
      />
    </section>
  );
}
