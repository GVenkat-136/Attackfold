import { Selector } from "@astryxdesign/core/Selector";
import {
  SideNav,
  SideNavHeading,
  SideNavItem,
  SideNavSection,
  useSideNavCollapse,
} from "@astryxdesign/core/SideNav";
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
import { useWorkspace } from "./workspace";

export function Sidebar() {
  const { hub, scopes, crumbs } = useWorkspace();
  const { pathname } = useLocation();
  const scopeId = activeScopeId(pathname, crumbs);
  const { sidebar } = usePreferences();
  const isTablet = useMediaQuery("(min-width: 768px) and (max-width: 1023px)");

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
      collapsible={{
        isCollapsed: sidebar === "auto" ? isTablet : sidebar === "collapsed",
        onCollapsedChange: (isCollapsed) =>
          setPreferences({ sidebar: isCollapsed ? "collapsed" : "open" }),
      }}
      header={<SideNavHeading heading="Attackfold" headingHref="/" icon={<Mark />} />}
      topContent={<HubSwitcher />}
      footer={<AccountMenu />}
    >
      <SideNavSection title="Workspace">
        {items(overview ? [overview] : [])}
        {scopes.length > 0 && (
          <SideNavItem label="Scopes" icon={<NavIcon name="scopes" />}>
            {scopes.map((scope) => (
              <SideNavItem
                key={scope.id}
                label={scope.name}
                href={`/scopes/${scope.id}`}
                isSelected={scope.id === scopeId}
              />
            ))}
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
