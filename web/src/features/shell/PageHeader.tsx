import { Heading } from "@astryxdesign/core/Heading";
import { useEffect, type ReactNode } from "react";
import { useLocation } from "react-router";

import type { Crumb } from "./navigation";
import { useWorkspace } from "./workspace";

type Props = {
  title: string;
  /** Shown in the top header. */
  crumbs: Crumb[];
  badge?: ReactNode;
  /** Short facts about the page, under the title. */
  meta?: ReactNode;
  actions?: ReactNode;
  /** Details that belong to the heading, shown above its dividing line. */
  children?: ReactNode;
};

export function PageHeader({ title, crumbs, badge, meta, actions, children }: Props) {
  const { setCrumbs } = useWorkspace();
  const { pathname } = useLocation();
  // The array is new on every render, so compare what it says.
  const key = JSON.stringify(crumbs);

  useEffect(() => {
    document.title = `${title} · Attackfold`;
  }, [title]);
  useEffect(() => {
    setCrumbs(pathname, JSON.parse(key) as Crumb[]);
  }, [key, pathname, setCrumbs]);

  return (
    <header className="flex flex-col gap-3 border-b border-border pb-3">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-1">
          <div className="flex flex-wrap items-center gap-3">
            <Heading level={1}>{title}</Heading>
            {badge}
          </div>
          {meta}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
      {children}
    </header>
  );
}
