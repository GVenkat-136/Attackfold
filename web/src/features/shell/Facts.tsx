import { Text } from "@astryxdesign/core/Text";
import type { ReactNode } from "react";

/** Label and value pairs on as few lines as fit. Empty values are left out. */
export function Facts({ label, items }: { label: string; items: [string, ReactNode][] }) {
  return (
    <section aria-label={label}>
      <dl className="flex flex-wrap gap-x-6 gap-y-1">
        {items
          .filter(([, value]) => value)
          .map(([term, value]) => (
            <div key={term} className="flex min-w-0 items-baseline gap-2">
              <dt>
                <Text type="supporting" color="secondary">
                  {term}
                </Text>
              </dt>
              <dd>
                <Text weight="semibold" wordBreak="break-word">
                  {value}
                </Text>
              </dd>
            </div>
          ))}
      </dl>
    </section>
  );
}
