import { Banner } from "@astryxdesign/core/Banner";
import { Button } from "@astryxdesign/core/Button";
import { TextInput } from "@astryxdesign/core/TextInput";
import { useState, type FormEvent } from "react";

type Props = {
  label: string;
  action: string;
  initialName?: string;
  /** Returns an error sentence, or null when saved. */
  onSave: (name: string) => Promise<string | null>;
  onCancel?: () => void;
};

export function NameForm({ label, action, initialName = "", onSave, onCancel }: Props) {
  const [name, setName] = useState(initialName);
  const [isSaving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return setError("Enter a name.");
    setSaving(true);
    setError(null);
    const problem = await onSave(name.trim());
    setSaving(false);
    setError(problem);
    if (!problem) setName(initialName);
  }

  return (
    <form onSubmit={(event) => void save(event)} className="flex w-full max-w-md flex-col gap-3">
      <TextInput label={label} value={name} onChange={setName} hasAutoFocus />
      {error && <Banner status="error" role="alert" title={error} />}
      <div className="flex gap-3">
        <Button type="submit" label={action} variant="primary" isLoading={isSaving} />
        {onCancel && <Button label="Cancel" onClick={onCancel} />}
      </div>
    </form>
  );
}
