import { Text } from "@astryxdesign/core/Text";

import type { ScopeDetail } from "../../types/api";
import { COMPLIANCE_NAMES, CRITICALITY_NAMES, DATA_NAMES, LIFECYCLE_NAMES } from "./scopeOptions";

/** What has been said about the project. Unset fields are left out. */
export function ScopeFacts({ scope }: { scope: ScopeDetail }) {
  const facts = [
    ["Business Criticality", scope.criticality && CRITICALITY_NAMES[scope.criticality]],
    ["Lifecycle", scope.lifecycle && LIFECYCLE_NAMES[scope.lifecycle]],
    ["Data Handled", scope.data_types.map((type) => DATA_NAMES[type]).join(", ")],
    ["Compliance", scope.compliance.map((item) => COMPLIANCE_NAMES[item]).join(", ")],
    ["Security Contact", scope.contact_name],
    ["Tags", scope.tags.join(", ")],
  ].filter((fact) => fact[1]);
  if (!scope.description && facts.length === 0) return null;
  return (
    <section aria-label="Scope details" className="flex flex-col gap-3 border-b border-border pb-6">
      {scope.description && (
        <Text as="p" wordBreak="break-word">
          {scope.description}
        </Text>
      )}
      <dl className="grid gap-x-8 gap-y-2 sm:grid-cols-2">
        {facts.map(([term, value]) => (
          <div key={term} className="flex gap-3">
            <dt className="w-40 shrink-0">
              <Text color="secondary">{term}</Text>
            </dt>
            <dd className="min-w-0 flex-1">
              <Text wordBreak="break-word">{value}</Text>
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
