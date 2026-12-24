import { Avatar } from "@astryxdesign/core/Avatar";
import { Button } from "@astryxdesign/core/Button";
import { Selector } from "@astryxdesign/core/Selector";
import { SideNav, SideNavHeading, SideNavItem, SideNavSection } from "@astryxdesign/core/SideNav";
import { Text } from "@astryxdesign/core/Text";
import { useLocation, useNavigate } from "react-router";

import { LOGOUT_PATH } from "../auth/authPaths";
import { NavIcon } from "./icons";
import { hubHref, IN_PROGRESS, isActive, visibleTo, WORKSPACE, type NavEntry } from "./navigation";
import { useWorkspace } from "./workspace";

export function Sidebar() {
  const { me, hub, leave } = useWorkspace();
  const { pathname } = useLocation();
  const navigate = useNavigate();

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

  return (
    <SideNav
      header={<SideNavHeading heading="Attackfold" headingHref="/" />}
      topContent={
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
      }
      footer={
        <div className="flex items-center gap-3 p-2">
          <Avatar src={me.user.avatar_url ?? undefined} name={me.user.name} size={32} />
          <div className="min-w-0 flex-1">
            <Text as="p" maxLines={1}>
              {me.user.name}
            </Text>
          </div>
          <Button label="Sign Out" size="sm" variant="ghost" onClick={() => void leave(LOGOUT_PATH)} />
        </div>
      }
    >
      <SideNavSection title="Workspace">{items(WORKSPACE)}</SideNavSection>
      <SideNavSection title="Development in Progress">{items(IN_PROGRESS)}</SideNavSection>
      <SideNavSection title="Account">
        <SideNavItem
          label="Profile"
          icon={<NavIcon name="profile" />}
          href="/profile"
          isSelected={pathname === "/profile"}
        />
      </SideNavSection>
    </SideNav>
  );
}
