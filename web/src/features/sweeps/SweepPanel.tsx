import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";
import { useNavigate } from "react-router";

import type { SweepDetail, SweepSummary } from "../../types/api";
import { request } from "../api/client";
import { useResource } from "../api/useResource";
import { LoadError, Loading } from "../shell/States";
import { isWaiting } from "./labels";
import { SweepRows } from "./SweepRows";
import { usePolling } from "./usePolling";

export function SweepPanel({ assetId, canRun }: { assetId: string; canRun: boolean }) {
  const path = `/api/v1/assets/${assetId}/sweeps`;
  const sweeps = useResource<SweepSummary[]>(path);
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  usePolling(sweeps.result?.ok === true && sweeps.result.data.some((s) => isWaiting(s.status)), sweeps.reload);

  if (!sweeps.result) return <Loading />;
  if (!sweeps.result.ok) return <LoadError {...sweeps.result} onRetry={() => void sweeps.reload()} />;
  const list = sweeps.result.data;

  async function run() {
    setBusy(true);
    setError(null);
    const result = await request<SweepDetail>(path, "POST");
    setBusy(false);
    if (result.ok) void navigate(`/sweeps/${result.data.id}`);
    else setError(result.message);
  }

  return (
    <section aria-labelledby="sweeps-heading" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Heading level={2} id="sweeps-heading">
          Sweeps
        </Heading>
        {canRun && <Button label="Run Sweep" variant="primary" isLoading={busy} onClick={() => void run()} />}
      </div>
      <Text as="p" color="secondary">
        A Sweep looks for secrets in the default branch and its history. Only public GitHub, GitLab
        and Bitbucket repositories can be scanned so far.
      </Text>
      {error && <Banner status="error" role="alert" title={error} />}
      {list.length === 0 ? (
        <Text as="p">Not scanned yet.</Text>
      ) : (
        <SweepRows sweeps={list} />
      )}
    </section>
  );
}
