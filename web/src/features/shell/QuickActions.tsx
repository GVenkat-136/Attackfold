import { DropdownMenu } from "@astryxdesign/core/DropdownMenu";
import { useLocation, useNavigate } from "react-router";

import { NavIcon } from "./icons";
import { activeScopeId } from "./navigation";
import type { OpenRequest } from "./useOpenRequest";
import { useWorkspace } from "./workspace";

/** Shortcuts to things this person is allowed to create right now. */
export function QuickActions() {
  const { hub, scopes, crumbs } = useWorkspace();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const scope = scopes.find((item) => item.id === activeScopeId(pathname, crumbs));

  const open = (to: string, form: OpenRequest) => void navigate(to, { state: { open: form } });
  const items = [
    ...(scope && scope.role !== "auditor"
      ? [{ label: `Add Asset to ${scope.name}`, onClick: () => open(`/scopes/${scope.id}`, "asset") }]
      : []),
    ...(hub && hub.role !== "auditor"
      ? [{ label: "New Scope", onClick: () => void navigate(`/hubs/${hub.id}/scopes/new`) }]
      : []),
    { label: "New Hub", onClick: () => void navigate("/hubs/new") },
  ];

  return (
    <DropdownMenu
      alignment="end"
      menuWidth={220}
      items={items}
      button={{
        label: "Create",
        variant: "secondary",
        size: "sm",
        icon: <NavIcon name="plus" />,
      }}
    />
  );
}
