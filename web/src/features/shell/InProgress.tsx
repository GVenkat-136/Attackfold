import { Badge } from "@astryxdesign/core/Badge";
import { Card } from "@astryxdesign/core/Card";
import { Text } from "@astryxdesign/core/Text";

export function InProgressBadge() {
  return <Badge variant="neutral" label="Development in Progress" />;
}

/** Says what is coming, without controls or sample data that would look real. */
export function InProgressNotice({ summary, planned }: { summary: string; planned: string[] }) {
  return (
    <Card>
      <div className="flex flex-col gap-3">
        <div>
          <InProgressBadge />
        </div>
        <Text as="p">{summary}</Text>
        <Text as="p" color="secondary">
          Planned:
        </Text>
        <ul className="flex list-disc flex-col gap-1 pl-5">
          {planned.map((item) => (
            <li key={item}>
              <Text>{item}</Text>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}
