import { Selector } from "@astryxdesign/core/Selector";
import {
  SideNav,
  SideNavCollapseButton,
  SideNavHeading,
  SideNavItem,
  SideNavSection,
  useSideNavCollapse,
} from "@astryxdesign/core/SideNav";
import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router";

import { setPreferences, usePreferences } from "../preferences/preferences";
import { useMediaQuery } from "../preferences/useMediaQuery";
import { AccountMenu } from "./AccountMenu";
import { NavIcon } from "./icons";
import {
  activeScopeId,
  hubHref,
  IN_PROGRESS,
  MANAGE,
  isActive,
  visibleTo,
  WORKSPACE,
  type NavEntry,
} from "./navigation";
import { loadRecent, opened, saveRecent, sidebarScopes } from "./scopeList";
import { useWorkspace } from "./workspace";

export function Sidebar() {
  const { hub, scopes, crumbs } = useWorkspace();
  const { pathname } = useLocation();
  const scopeId = activeScopeId(pathname, crumbs);
  const { sidebar } = usePreferences();
  const isTablet = useMediaQuery("(min-width: 768px) and (max-width: 1023px)");

  const isCollapsed = sidebar === "auto" ? isTablet : sidebar === "collapsed";
  const [recent, setRecent] = useState(loadRecent);
  useEffect(() => {
    if (!scopeId) return;
    setRecent((before) => {
      const next = opened(before, scopeId);
      saveRecent(next);
      return next;
    });
  }, [scopeId]);
  const canCreate = hub !== undefined && hub.role !== "auditor";
  const listed = sidebarScopes(scopes, recent);

  // The button moves when the sidebar changes width. Keyboard focus moves with it.
  const toggled = useRef(false);
  useEffect(() => {
    if (!toggled.current) return;
    toggled.current = false;
    if (document.activeElement === document.body) {
      document.querySelector<HTMLElement>('[aria-label="Toggle sidebar"]')?.focus();
    }
  }, [isCollapsed]);
  const collapsible = {
    isCollapsed,
    onCollapsedChange: (next: boolean) => {
      toggled.current = true;
      setPreferences({ sidebar: next ? "collapsed" : "open" });
    },
  };
  const toggle = <SideNavCollapseButton collapsible={collapsible} size="sm" label="Toggle sidebar" />;

  const items = (entries: NavEntry[]) =>
    hub &&
    visibleTo(entries, hub.role).map((entry) => (
      <SideNavItem
        key={entry.label}
        label={entry.label}
        icon={<NavIcon name={entry.icon} />}
        href={hubHref(hub.id, entry.path)}
        isSelected={isActive(pathname, hub.id, entry.path)}
      />
    ));
  const [overview, ...workspace] = WORKSPACE;

  return (
    <SideNav
      // The button sits beside the logo, so the built-in one at the bottom is off.
      collapsible={{ ...collapsible, hasButton: false }}
      header={
        <div className="flex flex-col items-center gap-1 border-b border-border pb-2">
          <div className="w-full">
            <SideNavHeading
              heading="Attackfold"
              subheading="Find and fix security risks"
              headingHref="/"
              icon={<Mark />}
              headerEndContent={toggle}
            />
          </div>
          {/* The heading drops its end content in the narrow rail, so it goes underneath. */}
          {isCollapsed && toggle}
        </div>
      }
      topContent={<HubSwitcher />}
      footer={<AccountMenu />}
    >
      <SideNavSection title="Workspace">
        {items(overview ? [overview] : [])}
        {(scopes.length > 0 || canCreate) && (
          <SideNavItem label="Scopes" icon={<NavIcon name="scopes" />}>
            {canCreate && (
              <SideNavItem
                label="New Scope"
                icon={<NavIcon name="plus" />}
                href={`/hubs/${hub.id}/scopes/new`}
                isSelected={pathname === `/hubs/${hub.id}/scopes/new`}
              />
            )}
            {listed.map((scope) => (
              <SideNavItem
                key={scope.id}
                label={scope.name}
                href={`/scopes/${scope.id}`}
                isSelected={scope.id === scopeId}
              />
            ))}
            {hub && scopes.length > listed.length && (
              <SideNavItem label={`All Scopes (${scopes.length})`} href={hubHref(hub.id, "")} />
            )}
          </SideNavItem>
        )}
        {items(workspace)}
      </SideNavSection>
      {hub && visibleTo(MANAGE, hub.role).length > 0 && (
        <SideNavSection title="Manage">{items(MANAGE)}</SideNavSection>
      )}
      <SideNavSection title="Coming Soon">{items(IN_PROGRESS)}</SideNavSection>
    </SideNav>
  );
}

// Keeps the product identifiable when the sidebar is only icons wide.
function Mark() {
  return (
    <span
      aria-hidden="true"
      className="flex size-7 items-center justify-center rounded-md bg-accent font-bold text-on-accent"
    >
      A
    </span>
  );
}

function HubSwitcher() {
  const { me, hub } = useWorkspace();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  // There is no room for it in the narrow rail.
  if (useSideNavCollapse().isCollapsed) return null;
  return (
    <Selector
      label="Hub"
      isLabelHidden
      placeholder="Choose a Hub"
      options={[
        ...me.hubs.map((item) => ({ value: item.id, label: item.name })),
        { value: "new", label: "Create a Hub" },
      ]}
      value={pathname === "/hubs/new" ? undefined : hub?.id}
      onChange={(value) => void navigate(value === "new" ? "/hubs/new" : `/hubs/${value}`)}
    />
  );
}
