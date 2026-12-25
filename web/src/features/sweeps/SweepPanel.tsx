import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { Play } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router";

import type { SweepDetail, SweepSummary } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { LoadError, Loading } from "../shell/States";
import { ComparePanel } from "./ComparePanel";
import { isWaiting } from "./labels";
import { SweepRows } from "./SweepRows";
import { usePolling } from "./usePolling";
import { DEFAULT_BRANCH, VersionPicker } from "./VersionPicker";

type Props = {
  assetId: string;
  targetId: string;
  branch: string | null;
  canRun: boolean;
  onSweepEnd: () => void;
  /** Which repository, when the Asset has several. */
  chooser?: ReactNode;
  /** Where in the page header the controls go. */
  slot: HTMLElement | null;
};

const LATEST = 3;

export function SweepPanel({ assetId, targetId, branch, canRun, onSweepEnd, chooser, slot }: Props) {
  const path = `/api/v1/assets/${assetId}/sweeps`;
  const sweeps = useResource<SweepSummary[]>(`${path}?target_id=${targetId}`);
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(false);
  const [versions, setVersions] = useState<string[]>([DEFAULT_BRANCH]);
  const waiting = sweeps.result?.ok ? sweeps.result.data.filter((s) => isWaiting(s.status)).length : 0;
  usePolling(waiting > 0, sweeps.reload);
  const before = useRef(0);
  useEffect(() => {
    if (waiting < before.current) onSweepEnd();
    before.current = waiting;
  }, [waiting, onSweepEnd]);

  if (!sweeps.result) return <Loading />;
  if (!sweeps.result.ok) return <LoadError {...sweeps.result} onRetry={() => void sweeps.reload()} />;
  const list = sweeps.result.data;

  async function run() {
    setBusy(true);
    setError(null);
    // The default branch is scanned by asking for no name.
    const named = versions.filter((version) => version !== DEFAULT_BRANCH);
    const runs = [
      ...(versions.includes(DEFAULT_BRANCH) && named.length ? [[]] : []),
      named,
    ];
    let started: SweepSummary[] = [];
    for (const wanted of runs) {
      const result = await request<SweepSummary[]>(path, "POST", { versions: wanted, target_id: targetId });
      if (!result.ok) {
        setError(result.message);
        break;
      }
      started = [...started, ...result.data];
    }
    setBusy(false);
    const [first] = started;
    if (first && started.length === 1) void navigate(`/sweeps/${first.id}`);
    else await sweeps.reload();
  }

  return (
    <section aria-labelledby="sweeps-heading" className="flex flex-col gap-3">
      {/* The tab already says it; screen readers still get a heading. */}
      <span className="sr-only">
        <Heading level={2} id="sweeps-heading">
          Sweeps
        </Heading>
      </span>
      {slot &&
        createPortal(
          <>
            {chooser}
          {canRun && (
            <VersionPicker
              assetId={assetId}
              targetId={targetId}
              branch={branch}
              value={versions}
              onChange={setVersions}
              action={
                <Button
                  label="Run Sweep"
                  variant="primary"
                      icon={<Play aria-hidden="true" size={16} />}
                  isLoading={busy}
                  isDisabled={versions.length === 0}
                  onClick={() => void run()}
                />
              }
            />
          )}
          </>,
          slot,
        )}
      {error && <Banner status="error" role="alert" title={error} />}
      {list.length === 0 ? (
        <Text as="p">
          Not scanned yet. GitHub, GitLab and Bitbucket repositories work. Private ones need a
          connected GitHub account.
        </Text>
      ) : (
        // Newest first. Older ones wait behind a button, so findings stay in view.
        <SweepRows sweeps={showAll ? list : list.slice(0, LATEST)} />
      )}
      {list.length > LATEST && (
        <div>
          <Button
            label={showAll ? "Show Fewer Sweeps" : `Show All ${list.length} Sweeps`}
            variant="ghost"
            size="sm"
            onClick={() => setShowAll(!showAll)}
          />
        </div>
      )}
      <ComparePanel assetId={assetId} sweeps={list} />
    </section>
  );
}
