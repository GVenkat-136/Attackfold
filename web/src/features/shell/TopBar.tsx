import { useAppShellMobile } from "@astryxdesign/core/AppShell";
import { BreadcrumbItem, Breadcrumbs } from "@astryxdesign/core/Breadcrumbs";
import { IconButton } from "@astryxdesign/core/IconButton";
import { MobileNavToggle } from "@astryxdesign/core/MobileNav";
import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router";

import { NotificationBell } from "../notifications/NotificationBell";
import { useMediaQuery } from "../preferences/useMediaQuery";
import { GlobalSearch } from "../search/GlobalSearch";
import { NavIcon } from "./icons";
import { QuickActions } from "./QuickActions";
import { useWorkspace } from "./workspace";

export function TopBar() {
  const { crumbs } = useWorkspace();
  const { pathname } = useLocation();
  // A phone has room for one step: the parent, since the page title names the page.
  const isPhone = useMediaQuery("(max-width: 639px)");
  const shown = isPhone ? crumbs.slice(-2, -1) : crumbs;
  const steps = shown.length > 0 ? shown : crumbs.slice(-1);
  // On phones search opens on its own row, and closes after moving to a page.
  const [openOn, setOpenOn] = useState<string | null>(null);
  const isSearchOpen = openOn === pathname;
  // Menu rows do not all close the phone drawer themselves, so close it on every move.
  const { closeMobileNav } = useAppShellMobile();
  const lastPath = useRef(pathname);
  useEffect(() => {
    // Only on a real move: closeMobileNav changes identity when the drawer opens.
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    closeMobileNav();
  }, [pathname, closeMobileNav]);

  return (
    <div className="sticky top-0 z-10 border-b border-border bg-surface">
      <div className="flex h-14 items-center gap-2 px-4 sm:px-6">
        <div className="md:hidden">
          <MobileNavToggle />
        </div>
        <div className="min-w-0 flex-1 overflow-hidden whitespace-nowrap">
          <Breadcrumbs variant="supporting">
            {steps.map((crumb, index) => (
              <BreadcrumbItem
                key={`${index}-${crumb.label}`}
                href={crumb.href}
                isCurrent={crumb === crumbs.at(-1)}
              >
                {crumb.label}
              </BreadcrumbItem>
            ))}
          </Breadcrumbs>
        </div>
        <div className="hidden w-64 md:block lg:w-80">
          <GlobalSearch />
        </div>
        <div className="md:hidden">
          <IconButton
            label="Search"
            icon={<NavIcon name="search" />}
            variant="ghost"
            aria-expanded={isSearchOpen}
            onClick={() => setOpenOn(isSearchOpen ? null : pathname)}
          />
        </div>
        <QuickActions />
        <NotificationBell />
      </div>
      {isSearchOpen && (
        <div className="px-4 pb-3 md:hidden">
          <GlobalSearch />
        </div>
      )}
    </div>
  );
}
