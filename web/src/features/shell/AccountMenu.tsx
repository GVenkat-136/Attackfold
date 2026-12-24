import { Avatar } from "@astryxdesign/core/Avatar";
import { DropdownMenu } from "@astryxdesign/core/DropdownMenu";
import { useSideNavCollapse } from "@astryxdesign/core/SideNav";
import { Text } from "@astryxdesign/core/Text";

import { LOGOUT_PATH } from "../auth/authPaths";
import { NavIcon } from "./icons";
import { ACCOUNT } from "./navigation";
import { ROLE_NAMES } from "./roles";
import { useWorkspace } from "./workspace";

/** Who is signed in, at the bottom of the sidebar, with the account actions. */
export function AccountMenu() {
  const { me, hub, leave } = useWorkspace();
  const { isCollapsed } = useSideNavCollapse();
  const role = hub ? ROLE_NAMES[hub.role] : null;

  return (
    <DropdownMenu
      placement="above"
      menuWidth={240}
      header={
        <div className="flex min-w-0 flex-col px-3 py-2">
          <Text weight="bold" maxLines={1}>
            {me.user.name}
          </Text>
          <Text type="supporting" color="secondary" maxLines={1}>
            {me.user.email}
          </Text>
        </div>
      }
      items={[
        ...ACCOUNT.map((item) => ({
          label: item.label,
          href: item.path,
          icon: <NavIcon name={item.icon} />,
        })),
        { type: "divider" as const },
        { label: "Sign Out", onClick: () => void leave(LOGOUT_PATH) },
      ]}
      renderTrigger={(props) => (
        <button
          {...props}
          type="button"
          aria-label={`Account menu for ${me.user.name}`}
          className={`flex w-full min-w-0 items-center gap-3 rounded-lg p-1.5 text-left transition-colors hover:bg-accent-muted ${isCollapsed ? "justify-center" : ""}`}
        >
          <Avatar src={me.user.avatar_url ?? undefined} name={me.user.name} size={32} tooltip={false} />
          {!isCollapsed && (
            <>
              <span className="flex min-w-0 flex-1 flex-col">
                <Text weight="semibold" maxLines={1}>
                  {me.user.name}
                </Text>
                <Text type="supporting" color="secondary" maxLines={1}>
                  {role ? `${role} · ${me.user.email}` : me.user.email}
                </Text>
              </span>
              <NavIcon name="chevrons" />
            </>
          )}
        </button>
      )}
    />
  );
}
