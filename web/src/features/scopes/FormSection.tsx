import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useId, type ReactNode } from "react";

type Props = { title: string; description: string; isWide?: boolean; children: ReactNode };

/** A heading and what it is for, with the fields underneath. Sits beside another one. */
export function FormSection({ title, description, isWide, children }: Props) {
  const id = useId();
  return (
    <section aria-labelledby={id} className={`flex min-w-0 flex-col gap-4 border-t border-border pt-5 first:border-t-0 first:pt-0 ${isWide ? "lg:col-span-2" : "lg:[&:nth-child(2)]:border-t-0 lg:[&:nth-child(2)]:pt-0"}`}
    >
      <div className="flex flex-col gap-1">
        <Heading level={2} id={id}>
          {title}
        </Heading>
        <Text as="p" type="supporting" color="secondary">
          {description}
        </Text>
      </div>
      {children}
    </section>
  );
}
