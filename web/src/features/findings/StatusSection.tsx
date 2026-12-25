import { Button } from "@astryxdesign/core/Button";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import type { FindingSummary } from "../../types/api";
import { History } from "./History";
import { StatusForm } from "./StatusForm";

type Props = { finding: FindingSummary; onChanged: () => void; onReload: () => void };

/** One finding's status history and the way to change its status. */
export function StatusSection({ finding, onChanged, onReload }: Props) {
  const [isEditing, setEditing] = useState(false);
  const done = () => {
    setEditing(false);
    onChanged();
  };
  return (
    <div className="flex flex-col items-start gap-2">
      <div className="flex flex-wrap gap-3">
        {finding.can_change && !isEditing && (
          <Button label="Change Status" onClick={() => setEditing(true)} />
        )}
      </div>
      {isEditing && (
        <StatusForm
          findings={[finding]}
          onDone={done}
          onCancel={() => setEditing(false)}
          onReload={() => {
            setEditing(false);
            onReload();
          }}
        />
      )}
      {/* Keyed so that a change loads the history again. */}
      <History key={finding.revision} findingId={finding.id} />
    </div>
  );
}
