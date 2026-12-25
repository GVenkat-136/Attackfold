import { AlertDialog } from "@astryxdesign/core/AlertDialog";
import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useRef, useState } from "react";
import { useParams, useSearchParams } from "react-router";

import { request } from "../../features/api/client";
import { useResource } from "../../features/api/useResource";
import { PageHeader } from "../../features/shell/PageHeader";
import { LoadError, Loading } from "../../features/shell/States";
import { useWorkspace } from "../../features/shell/workspace";
import type { AccountChoice, Connection, GitHubStatus, Redirect } from "../../types/api";

// The server sends one of these words back after the visit to GitHub.
const RESULTS: Record<string, { status: "success" | "info" | "error"; title: string }> = {
  connected: { status: "success", title: "GitHub is connected." },
  requested: {
    status: "info",
    title: "Your request was sent. Connect again after an organization owner approves it.",
  },
  failed: { status: "error", title: "We could not connect GitHub. Try again." },
  not_yours: {
    status: "error",
    title: "Your GitHub account cannot open that installation, so it was not connected.",
  },
};

function Chooser({ path, onChosen }: { path: string; onChosen: () => void }) {
  const choices = useResource<AccountChoice[]>(path);
  const [error, setError] = useState<string | null>(null);
  if (!choices.result) return <Loading />;
  if (!choices.result.ok) return <Text as="p">That choice has expired. Connect GitHub again.</Text>;

  async function choose(installation_id: number) {
    const result = await request(path, "POST", { installation_id });
    if (result.ok) onChosen();
    else setError(result.message);
  }

  return (
    <section aria-labelledby="choose-heading" className="flex flex-col gap-3">
      <Heading level={2} id="choose-heading">
        Choose an Account
      </Heading>
      {error && <Banner status="error" role="alert" title={error} />}
      {choices.result.data.map((choice) => (
        <div key={choice.installation_id} className="flex flex-wrap items-center gap-3">
          <Button label={`Connect ${choice.account}`} onClick={() => void choose(choice.installation_id)} />
          <Text color="secondary">Repositories: {choice.repository_count}</Text>
        </div>
      ))}
    </section>
  );
}

export function IntegrationsPage() {
  const hubId = encodeURIComponent(useParams().hubId ?? "");
  const hub = useWorkspace().me.hubs.find((item) => item.id === hubId);
  const base = `/api/v1/hubs/${hubId}/github`;
  const status = useResource<GitHubStatus>(base);
  const [params, setParams] = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [removing, setRemoving] = useState<Connection | null>(null);
  const section = useRef<HTMLElement>(null);
  const outcome = RESULTS[params.get("github") ?? ""];
  const choice = params.get("choose");

  if (!status.result) return <Loading />;
  if (!status.result.ok) return <LoadError {...status.result} onRetry={() => void status.reload()} />;
  const { configured, connections } = status.result.data;

  async function connect(install: boolean) {
    setBusy(true);
    setError(null);
    const result = await request<Redirect>(`${base}/connect`, "POST", { install });
    if (result.ok) window.location.assign(result.data.url);
    else {
      setBusy(false);
      setError(result.message);
    }
  }

  async function disconnect(connection: Connection) {
    const result = await request(`${base}/${connection.id}`, "DELETE");
    setRemoving(null);
    if (!result.ok) setError(result.message);
    await status.reload();
    // The row and its button are gone, so focus needs somewhere to go.
    section.current?.focus();
  }

  return (
    <>
      <PageHeader
        title="Integrations"
        crumbs={[{ label: hub?.name ?? "Hub", href: `/hubs/${hubId}` }, { label: "Integrations" }]}
      />
      {outcome && <Banner status={outcome.status} title={outcome.title} />}
      {error && <Banner status="error" role="alert" title={error} />}
      {choice && (
        <Chooser
          path={`${base}/choices/${encodeURIComponent(choice)}`}
          onChosen={() => {
            setParams({ github: "connected" });
            void status.reload();
          }}
        />
      )}
      <section ref={section} tabIndex={-1} aria-labelledby="github-heading" className="flex flex-col gap-3">
        <Heading level={2} id="github-heading">
          GitHub
        </Heading>
        <Text as="p">
          Connect GitHub to scan private repositories. Attackfold reads code only, and Scope Owners
          and Operators in this Hub can add the repositories that you can open.
        </Text>
        {!configured && <Text as="p">GitHub is not set up on this server yet.</Text>}
        {configured && connections.length === 0 && <Text as="p">Not connected.</Text>}
        <ul className="flex flex-col">
          {connections.map((connection) => (
            <li key={connection.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-border py-3">
              <div className="flex flex-col">
                <Text weight="semibold">{connection.account}</Text>
                <Text type="supporting" color="secondary">
                  Repositories: {connection.repository_count}
                </Text>
              </div>
              <Button label="Disconnect" variant="ghost" onClick={() => setRemoving(connection)} />
            </li>
          ))}
        </ul>
        {configured && (
          <div className="flex flex-wrap gap-3">
            <Button
              label={connections.length ? "Refresh Repositories" : "Connect GitHub"}
              variant="primary"
              isLoading={busy}
              onClick={() => void connect(false)}
            />
            <Button label="Add Another Account" onClick={() => void connect(true)} />
          </div>
        )}
      </section>
      <Text as="p" color="secondary">
        Jira, Slack and other tools are in development.
      </Text>
      <AlertDialog
        isOpen={removing !== null}
        onOpenChange={(open) => !open && setRemoving(null)}
        title="Disconnect GitHub?"
        description={`Private repositories of ${removing?.account} can no longer be scanned. Past findings stay.`}
        actionLabel="Disconnect"
        onAction={() => removing && void disconnect(removing)}
      />
    </>
  );
}
