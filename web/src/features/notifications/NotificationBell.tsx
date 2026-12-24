import { IconButton } from "@astryxdesign/core/IconButton";
import { Popover } from "@astryxdesign/core/Popover";
import { Text } from "@astryxdesign/core/Text";

import { InProgressBadge } from "../shell/InProgress";
import { NavIcon } from "../shell/icons";

/** The dot appears only for real unread messages. Nothing sends any yet. */
export function NotificationBell({ unread = 0 }: { unread?: number }) {
  return (
    <Popover
      label="Notifications"
      alignment="end"
      width={300}
      content={
        <div className="flex flex-col gap-2">
          <Text weight="bold">Notifications</Text>
          <div>
            <InProgressBadge />
          </div>
          <Text as="p" color="secondary">
            Attackfold does not send notifications yet, so there is nothing to read.
          </Text>
        </div>
      }
    >
      <span className="relative inline-flex">
        <IconButton
          label={unread > 0 ? `Notifications, ${unread} unread` : "Notifications"}
          icon={<NavIcon name="bell" />}
          variant="ghost"
        />
        {unread > 0 && (
          <span aria-hidden="true" className="absolute right-1 top-1 size-2 rounded-full bg-accent" />
        )}
      </span>
    </Popover>
  );
}
