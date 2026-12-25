import type { ContactOption, ScopeDetail, ScopeRequest } from "../../types/api";
import { useResource } from "../api/useResource";
import { LoadError, Loading } from "../shell/States";
import { ScopeForm } from "./ScopeForm";

type Props = {
  scope: ScopeDetail;
  onSave: (scope: ScopeRequest) => Promise<string | null>;
  onCancel: () => void;
};

export function EditScope({ scope, onSave, onCancel }: Props) {
  const contacts = useResource<ContactOption[]>(`/api/v1/scopes/${scope.id}/contacts`);
  if (!contacts.result) return <Loading />;
  if (!contacts.result.ok) return <LoadError {...contacts.result} onRetry={() => void contacts.reload()} />;
  const { name, description, criticality, lifecycle, data_types, compliance, tags, contact_id } = scope;
  return (
    <ScopeForm
      initial={{ name, description, criticality, lifecycle, data_types, compliance, tags, contact_id }}
      contacts={contacts.result.data}
      action="Save Scope"
      onSave={onSave}
      onCancel={onCancel}
    />
  );
}
