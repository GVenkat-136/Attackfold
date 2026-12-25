import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import { useId, type ReactNode } from "react";

import { IconTile, type AnyIcon } from "../shell/icons";

type Props = { title: string; description: string; icon?: AnyIcon; children: ReactNode };

/** A heading and what it is for, with the fields underneath. Sits beside another one. */
export function FormSection({ title, description, icon, children }: Props) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="flex min-w-0 flex-col gap-4 border-t border-border pt-5 first:border-t-0 first:pt-0 lg:[&:nth-child(2)]:border-t-0 lg:[&:nth-child(2)]:pt-0">
      <div className="flex items-start gap-3">
        {icon && <IconTile name={icon} />}
        <div className="flex min-w-0 flex-col gap-1">
          <Heading level={2} id={id}>
            {title}
          </Heading>
          <Text as="p" type="supporting" color="secondary">
            {description}
          </Text>
        </div>
      </div>
      {children}
    </section>
  );
}
