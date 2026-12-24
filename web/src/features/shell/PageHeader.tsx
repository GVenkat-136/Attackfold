import { BreadcrumbItem, Breadcrumbs } from "@astryxdesign/core/Breadcrumbs";
import { Heading } from "@astryxdesign/core/Heading";
import { useEffect, type ReactNode } from "react";

export type Crumb = { label: string; href?: string };

type Props = {
  title: string;
  crumbs?: Crumb[];
  badge?: ReactNode;
  /** Short facts about the page, under the title. */
  meta?: ReactNode;
  actions?: ReactNode;
};

export function PageHeader({ title, crumbs, badge, meta, actions }: Props) {
  useEffect(() => {
    document.title = `${title} · Attackfold`;
  }, [title]);

  return (
    <header className="flex flex-col gap-3 border-b border-border pb-5">
      {crumbs && (
        <Breadcrumbs variant="supporting">
          {crumbs.map((crumb) => (
            <BreadcrumbItem key={crumb.label} href={crumb.href} isCurrent={!crumb.href}>
              {crumb.label}
            </BreadcrumbItem>
          ))}
        </Breadcrumbs>
      )}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-2">
          <div className="flex flex-wrap items-center gap-3">
            <Heading level={1}>{title}</Heading>
            {badge}
          </div>
          {meta}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </header>
  );
}
