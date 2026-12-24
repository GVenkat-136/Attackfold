import type { Role } from "../../types/api";

export const ROLE_NAMES: Record<Role, string> = {
  owner: "Owner",
  operator: "Operator",
  auditor: "Auditor",
};
