import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { Text } from "@astryxdesign/core/Text";

export function NotPublishedPage({ title }: { title: string }) {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-body px-4 text-primary">
      <Heading level={1}>{title}</Heading>
      <Text as="p" display="block" justify="center">
        This page is not published yet.
      </Text>
      <Link href="/">Back to the Home Page</Link>
    </main>
  );
}
