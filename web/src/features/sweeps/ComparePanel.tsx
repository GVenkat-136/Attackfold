import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Selector } from "@astryxdesign/core/Selector";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import type { Comparison, SweepSummary } from "../../types/api";
import { request } from "../api/client";
import { FindingList } from "./FindingList";
import { versionName } from "./labels";
import { when } from "./SweepRows";

const GROUPS = [
  ["new", "New"],
  ["fixed", "No Longer Found"],
  ["unchanged", "Unchanged"],
  ["not_compared", "Not Compared"],
] as const;

function Result({ result, onChanged }: { result: Comparison; onChanged: () => void }) {
  return (
    <div role="status" className="flex flex-col gap-4">
      <Text as="p">
        {GROUPS.map(([key, name]) => `${name}: ${result[key].length}`).join(". ")}.
      </Text>
      {result.not_compared.length > 0 && (
        <Text as="p" color="secondary">
          Not compared means a scanner did not run fully on both versions.
        </Text>
      )}
      {GROUPS.filter(([key]) => result[key].length > 0).map(([key, name]) => (
        <div key={key} className="flex flex-col gap-2">
          <Heading level={3}>{name}</Heading>
          <FindingList
            findings={result[key]}
            // What is no longer found was only seen in the first Sweep.
            sweepId={key === "fixed" ? result.base.id : result.head.id}
            onChanged={onChanged}
          />
        </div>
      ))}
    </div>
  );
}

/** Compares two finished Sweeps: what is new in the second and what has gone. */
export function ComparePanel({ assetId, sweeps }: { assetId: string; sweeps: SweepSummary[] }) {
  const finished = sweeps.filter((sweep) => sweep.status === "finished");
  const [base, setBase] = useState<string | null>(null);
  const [head, setHead] = useState<string | null>(null);
  const [result, setResult] = useState<Comparison | null>(null);
  const [error, setError] = useState<string | null>(null);
  if (finished.length < 2) return null;

  const options = finished.map((sweep) => ({
    value: sweep.id,
    label: `${versionName(sweep.version)}, ${when(sweep.created_at)}`,
  }));

  async function compare() {
    setError(null);
    const query = new URLSearchParams({ base: base ?? "", head: head ?? "" });
    const response = await request<Comparison>(`/api/v1/assets/${assetId}/comparison?${query}`);
    if (response.ok) setResult(response.data);
    else setError(response.message);
  }

  return (
    <div className="flex flex-col gap-3 border-t border-border pt-4">
      <Heading level={3}>Compare Versions</Heading>
      <div className="flex flex-wrap items-end gap-3">
        <div className="w-full max-w-xs">
          <Selector label="From" options={options} value={base} onChange={(next) => { setBase(next); setResult(null); }} hasClear />
        </div>
        <div className="w-full max-w-xs">
          <Selector label="To" options={options} value={head} onChange={(next) => { setHead(next); setResult(null); }} hasClear />
        </div>
        <Button
          label="Compare"
          variant="secondary"
          isDisabled={!base || !head || base === head}
          onClick={() => void compare()}
        />
      </div>
      {error && <Banner status="error" role="alert" title={error} />}
      {result && <Result result={result} onChanged={() => void compare()} />}
    </div>
  );
}
