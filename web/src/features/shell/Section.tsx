import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useId, type ReactNode } from "react";

type Props = { title: string; description?: string; children: ReactNode };

/** A titled block, separated by a line instead of a card. */
export function Section({ title, description, children }: Props) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="grid gap-4 border-b border-border pb-8 last:border-b-0 md:grid-cols-[14rem_1fr] md:gap-8">
      <div className="flex flex-col gap-1">
        <Heading level={2} id={id}>
          {title}
        </Heading>
        {description && (
          <Text as="p" type="supporting" color="secondary">
            {description}
          </Text>
        )}
      </div>
      <div className="flex min-w-0 flex-col items-start gap-3">{children}</div>
    </section>
  );
}
