import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { CodeBlock } from "@astryxdesign/core/CodeBlock";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useEffect, useState } from "react";

import type { Proof, VerificationMethod } from "../../types/api";
import { request } from "../api/client";

type Props = {
  targetId: string;
  proof: Proof;
  canManage: boolean;
  onChange: () => Promise<void>;
};

export function ProofPanel({ targetId, proof, canManage, onChange }: Props) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<VerificationMethod | null>(null);

  // A worker does the check, so ask again until it has an answer.
  useEffect(() => {
    if (proof.status !== "checking") return;
    const timer = window.setInterval(() => void onChange(), 2000);
    return () => window.clearInterval(timer);
  }, [proof.status, onChange]);

  async function check(method: VerificationMethod) {
    setBusy(method);
    setError(null);
    const result = await request(`/api/v1/targets/${targetId}/verification`, "POST", { method });
    await onChange();
    setError(result.ok ? null : result.message);
    setBusy(null);
  }

  return (
    <section aria-labelledby={`proof-${targetId}`} className="flex flex-col gap-3 pt-3 sm:pl-12">
      <Heading level={3} id={`proof-${targetId}`}>
        Ownership
      </Heading>
      <div role="status">
        {proof.status === "verified" && (
          <Banner status="success" title="Ownership verified" />
        )}
        {proof.status === "checking" && (
          <Banner
            status="info"
            title="Checking"
            description="This usually takes a few seconds. If it does not finish, check again."
          />
        )}
        {proof.status === "failed" && (
          <Banner status="error" title="Verification failed" description={proof.message ?? undefined} />
        )}
        {proof.status === "unverified" && (
          <Text as="p">Prove that you own this target before it can be actively tested.</Text>
        )}
      </div>
      {error && <Banner status="error" role="alert" title={error} />}
      {proof.status !== "verified" && (
        <div className="grid items-start gap-x-10 gap-y-6 lg:grid-cols-2">
          <div className="lg:col-span-2">
            <Text as="p" color="secondary">
              Use either way.
            </Text>
          </div>
          <div className="flex min-w-0 flex-col gap-2">
            <Heading level={4}>DNS Record</Heading>
            <Text as="p">Add a TXT record with this name and value.</Text>
            <CodeBlock title="Name" code={proof.dns_record_name} isWrapped />
            <CodeBlock title="Value" code={proof.value} isWrapped />
            {canManage && (
              <div>
                <Button label="Check DNS Record" isLoading={busy === "dns"} onClick={() => void check("dns")} />
              </div>
            )}
          </div>
          <div className="flex min-w-0 flex-col gap-2">
            <Heading level={4}>File on the Site</Heading>
            <Text as="p">Publish a plain text file that contains only the value above.</Text>
            <CodeBlock title="Address" code={proof.file_url} isWrapped />
            {canManage && (
              <div>
                <Button label="Check File" isLoading={busy === "file"} onClick={() => void check("file")} />
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
