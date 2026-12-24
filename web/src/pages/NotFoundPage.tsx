import { LoadError } from "../features/shell/States";

export function NotFoundPage() {
  return <LoadError status={404} message="We could not find that page." onRetry={() => {}} />;
}
