import { SelectableCard } from "@astryxdesign/core/SelectableCard";
import { SelectableCardGroup } from "@astryxdesign/core/SelectableCardGroup";
import { Text } from "@astryxdesign/core/Text";

import { IconTile, type AnyIcon } from "../shell/icons";

type Props<T extends string> = {
  label: string;
  names: Record<T, string>;
  help: Record<T, string>;
  icons?: Record<T, AnyIcon>;
  columns: 1 | 2 | 3;
} & (
  | { multiple: true; value: T[]; onChange: (value: T[]) => void }
  | { multiple?: false; value: T | null; onChange: (value: T | null) => void }
);

// Written out in full, so Tailwind finds the class names.
const COLUMNS = { 1: "grid-cols-1", 2: "grid-cols-1 sm:grid-cols-2", 3: "grid-cols-1 sm:grid-cols-3" };

/** Choices shown as cards, each with a line saying what it means. */
export function ChoiceCards<T extends string>(props: Props<T>) {
  const { label, names, help, icons, columns } = props;
  const isChosen = (key: T) => (props.multiple ? props.value.includes(key) : props.value === key);
  // No tick box or radio on a card: its accent border says it is chosen.
  const cards = (Object.keys(names) as T[]).map((key) => (
    <SelectableCard key={key} value={key} label={names[key]} padding={3} renderIndicator={() => null}>
      <span className="flex items-start gap-3">
        {icons && <IconTile name={icons[key]} isActive={isChosen(key)} />}
        <span className="flex min-w-0 flex-col">
          <Text weight="semibold">{names[key]}</Text>
          <Text type="supporting" color="secondary">
            {help[key]}
          </Text>
        </span>
      </span>
    </SelectableCard>
  ));
  const layout = `!grid gap-2 ${COLUMNS[columns]}`;
  return props.multiple ? (
    <SelectableCardGroup
      label={label}
      type="multiple"
      value={props.value}
      onChange={(value: string[]) => props.onChange(value as T[])}
      controlClassName={layout}
    >
      {cards}
    </SelectableCardGroup>
  ) : (
    <SelectableCardGroup
      label={label}
      type="singleClearable"
      value={props.value}
      onChange={(value: string | null) => props.onChange(value as T | null)}
      controlClassName={layout}
    >
      {cards}
    </SelectableCardGroup>
  );
}
