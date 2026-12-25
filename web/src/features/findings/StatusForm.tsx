import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Selector } from "@astryxdesign/core/Selector";
import { TextArea } from "@astryxdesign/core/TextArea";
import { useState } from "react";

import type { FindingStatus, FindingSummary } from "../../types/api";
import { request } from "../api/client";
import { FINDING_STATUS_NAMES, needsReason } from "./status";

type Props = { findings: FindingSummary[]; onDone: () => void; onCancel: () => void; onReload: () => void };

export function StatusForm({ findings, onDone, onCancel, onReload }: Props) {
  const [status, setStatus] = useState<FindingStatus | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<{ message: string; stale: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  // The revision each one had when this form first showed it. A list that reloads behind
  // the form must not quietly move these on, or a newer decision would be overwritten.
  const [seen] = useState(() => new Map<string, number>());
  for (const { id, revision } of findings) if (!seen.has(id)) seen.set(id, revision);
  const missing = status !== null && needsReason(status) && !reason.trim();

  async function save() {
    setBusy(true);
    setError(null);
    const result = await request("/api/v1/findings/status", "POST", {
      status,
      reason,
      findings: findings.map(({ id }) => ({ id, revision: seen.get(id) })),
    });
    setBusy(false);
    if (result.ok) onDone();
    else setError({ message: result.message, stale: result.status === 409 });
  }

  return (
    <div className="flex max-w-xl flex-col items-start gap-3">
      {error && <Banner status="error" role="alert" title={error.message} />}
      {error?.stale && <Button label="Reload" onClick={onReload} />}
      <div className="w-full max-w-48">
        <Selector
          label="New Status"
          placeholder="Choose a status"
          options={Object.entries(FINDING_STATUS_NAMES).map(([value, label]) => ({ value, label }))}
          value={status ?? undefined}
          onChange={(next) => setStatus(next as FindingStatus)}
        />
      </div>
      <TextArea
        label="Reason"
        description="Everyone who can see this finding can read it. Do not paste secrets."
        isRequired={status !== null && needsReason(status)}
        isOptional={status !== null && !needsReason(status)}
        htmlMaxLength={500}
        rows={2}
        value={reason}
        onChange={setReason}
        width="100%"
      />
      <div className="flex flex-wrap gap-3">
        <Button
          label="Save Status"
          variant="primary"
          isDisabled={status === null || missing}
          isLoading={busy}
          onClick={() => void save()}
        />
        <Button label="Cancel" variant="ghost" onClick={onCancel} />
      </div>
    </div>
  );
}
