import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";

import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { Section } from "../../features/shell/Section";

const TERMS = [
  ["Hub", "Your team workspace."],
  ["Scope", "A product or program inside a Hub."],
  ["Asset", "One thing to scan, such as a repository or a web app."],
  ["Sweep", "One scan run for a version."],
];
const ROLES = [
  ["Owner", "Manages members and everything an Operator can do."],
  ["Operator", "Creates Scopes and manages Assets."],
  ["Auditor", "Reads only."],
];

function Definitions({ items }: { items: string[][] }) {
  return (
    <dl className="flex w-full flex-col">
      {items.map(([term, meaning]) => (
        <div key={term} className="flex flex-wrap gap-x-4 border-b border-border py-2 last:border-b-0">
          <dt className="w-24">
            <Text weight="semibold">{term}</Text>
          </dt>
          <dd className="min-w-0 flex-1">
            <Text color="secondary">{meaning}</Text>
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function HelpPage() {
  return (
    <>
      <PageHeader title="Help & Support" crumbs={[{ label: "Account" }, { label: "Help & Support" }]} />
      <Section title="Names We Use">
        <Definitions items={TERMS} />
      </Section>
      <Section title="Roles" description="A Scope role replaces your Hub role inside that Scope.">
        <Definitions items={ROLES} />
      </Section>
      <Section title="Proving Ownership">
        <Text as="p">
          Web apps, APIs and AI models need proof before they can be actively tested. Open the Asset
          and add the DNS record or file it shows.
        </Text>
      </Section>
      <Section title="Contact">
        <InProgressNotice
          summary="There is no support channel yet."
          planned={["A way to contact support", "Guides for each kind of scan"]}
        />
        <Link href="/contact">Contact Page</Link>
      </Section>
    </>
  );
}
