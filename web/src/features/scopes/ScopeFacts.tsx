import type { ScopeDetail } from "../../types/api";
import { Facts } from "../shell/Facts";
import { ROLE_NAMES } from "../shell/roles";
import { COMPLIANCE_NAMES, CRITICALITY_NAMES, DATA_NAMES, LIFECYCLE_NAMES } from "./scopeOptions";

/** Your role, then what has been said about the project. Unset fields are left out. */
export function ScopeFacts({ scope }: { scope: ScopeDetail }) {
  return (
    <Facts
      label="Scope details"
      items={[
        ["Your Role", ROLE_NAMES[scope.role]],
        ["Business Criticality", scope.criticality && CRITICALITY_NAMES[scope.criticality]],
        ["Lifecycle", scope.lifecycle && LIFECYCLE_NAMES[scope.lifecycle]],
        ["Data Handled", scope.data_types.map((type) => DATA_NAMES[type]).join(", ")],
        ["Compliance", scope.compliance.map((item) => COMPLIANCE_NAMES[item]).join(", ")],
        ["Security Contact", scope.contact_name],
        ["Tags", scope.tags.join(", ")],
      ]}
    />
  );
}
