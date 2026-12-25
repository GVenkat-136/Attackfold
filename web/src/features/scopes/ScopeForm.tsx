import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { Selector } from "@astryxdesign/core/Selector";
import { TextArea } from "@astryxdesign/core/TextArea";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState, type FormEvent } from "react";

import type { ContactOption, ScopeRequest } from "../../types/api";
import { ChoiceCards } from "./ChoiceCards";
import { FormSection } from "./FormSection";
import {
  COMPLIANCE_HELP,
  COMPLIANCE_NAMES,
  CRITICALITY_HELP,
  CRITICALITY_NAMES,
  DATA_HELP,
  DATA_NAMES,
  LIFECYCLE_HELP,
  LIFECYCLE_NAMES,
  pickData,
  splitTags,
} from "./scopeOptions";

type Props = {
  initial?: ScopeRequest;
  /** Who can be the security contact. A new Scope has no members yet. */
  contacts?: ContactOption[];
  action: string;
  /** Returns an error sentence, or null when saved. */
  onSave: (scope: ScopeRequest) => Promise<string | null>;
  onCancel: () => void;
};

const EMPTY: ScopeRequest = {
  name: "",
  description: "",
  criticality: null,
  lifecycle: null,
  data_types: [],
  compliance: [],
  tags: [],
  contact_id: null,
};

const options = (names: Record<string, string>) =>
  Object.entries(names).map(([value, label]) => ({ value, label }));

export function ScopeForm({ initial, contacts, action, onSave, onCancel }: Props) {
  const [scope, setScope] = useState<ScopeRequest>(initial ?? EMPTY);
  const [tags, setTags] = useState((initial?.tags ?? []).join(", "));
  const [isSaving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const set = (changes: Partial<ScopeRequest>) => setScope((current) => ({ ...current, ...changes }));

  async function save(event: FormEvent) {
    event.preventDefault();
    const list = splitTags(tags);
    if (!scope.name.trim()) return setError("Enter a name.");
    if (list.length > 10 || list.some((tag) => tag.length > 30)) {
      return setError("Use up to 10 tags of 30 characters each.");
    }
    setSaving(true);
    setError(null);
    const problem = await onSave({ ...scope, name: scope.name.trim(), tags: list });
    setSaving(false);
    setError(problem);
  }

  return (
    <form onSubmit={(event) => void save(event)} className="flex w-full flex-col gap-4">
      {/* Two sections to a row where there is room, to keep scrolling short. */}
      <div className="grid gap-x-10 gap-y-8 lg:grid-cols-2">
        <FormSection
          title="About the Project"
          description="The product or program you are testing. Only the name is required."
        >
          <TextInput label="Scope Name" value={scope.name} onChange={(name) => set({ name })} hasAutoFocus />
          <TextArea
            label="Description"
            isOptional
            rows={3}
            width="100%"
            htmlMaxLength={1000}
            description="Do not include passwords, tokens or keys."
            value={scope.description ?? ""}
            onChange={(description) => set({ description })}
          />
          {contacts && (
            <Selector
              label="Security Contact"
              description="Who is responsible for security here."
              placeholder="Not set"
              hasClear
              options={contacts.map((person) => ({ value: person.id, label: person.name }))}
              value={scope.contact_id ?? null}
              onChange={(value) => set({ contact_id: value })}
            />
          )}
          <TextInput
            label="Tags"
            isOptional
            description={
              contacts
                ? "Labels to group Scopes. Separate with commas."
                : "Separate with commas. You can name a security contact after adding members."
            }
            value={tags}
            onChange={setTags}
          />
        </FormSection>
        <FormSection
          title="Priority"
          description="Helps you decide what to fix first. It does not change finding severity."
        >
          <ChoiceCards
            label="Business Criticality"
            columns={2}
            names={CRITICALITY_NAMES}
            help={CRITICALITY_HELP}
            value={scope.criticality ?? null}
            onChange={(criticality) => set({ criticality })}
          />
          <ChoiceCards
            label="Lifecycle"
            columns={3}
            names={LIFECYCLE_NAMES}
            help={LIFECYCLE_HELP}
            value={scope.lifecycle ?? null}
            onChange={(lifecycle) => set({ lifecycle })}
          />
        </FormSection>
        <FormSection
          title="Data"
          description="What the project handles. It shows how serious a leak would be. Choose all that apply."
        >
          <ChoiceCards
            multiple
            label="Data Handled"
            columns={3}
            names={DATA_NAMES}
            help={DATA_HELP}
            value={scope.data_types ?? []}
            onChange={(values) => set({ data_types: pickData(scope.data_types ?? [], values) })}
          />
        </FormSection>
        <FormSection
          title="Compliance"
          description="Standards you work towards, for reports later. Choosing one does not mean it is met."
        >
          <ChoiceCards
            multiple
            label="Standards"
            columns={3}
            names={COMPLIANCE_NAMES}
            help={COMPLIANCE_HELP}
            value={scope.compliance ?? []}
            onChange={(compliance) => set({ compliance })}
          />
        </FormSection>
      </div>
      {error && <Banner status="error" role="alert" title={error} />}
      <div className="flex justify-end gap-3 border-t border-border pt-4">
        <Button label="Cancel" onClick={onCancel} />
        <Button type="submit" label={action} variant="primary" isLoading={isSaving} />
      </div>
    </form>
  );
}
