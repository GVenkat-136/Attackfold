import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Skeleton } from "@astryxdesign/core/Skeleton";

export function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading" className="flex flex-col gap-4">
      <Skeleton width="min(100%, 20rem)" height={32} />
      <Skeleton height={56} index={1} />
      <Skeleton height={56} index={2} />
    </div>
  );
}

type Problem = { status: number; message: string };

/** Failed, no access and not found, each in plain words. */
export function LoadError({ status, message, onRetry }: Problem & { onRetry: () => void }) {
  if (status === 403) return <EmptyState headingLevel={1} title="No Access" description={message} />;
  if (status === 404) return <EmptyState headingLevel={1} title="Page Not Found" description={message} />;
  return (
    <EmptyState
      headingLevel={1}
      title="We Could Not Load This Page"
      description={message}
      actions={<Button label="Try Again" variant="primary" onClick={onRetry} />}
    />
  );
}
