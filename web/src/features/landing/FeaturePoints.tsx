import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";

const POINTS = [
  {
    title: "Five Testing Areas",
    text: "Scan mobile apps, web apps, APIs, infrastructure and AI systems.",
  },
  {
    title: "Findings With Proof",
    text: "Each confirmed finding is shown with its evidence, next to a plain explanation.",
  },
  {
    title: "Live Team Collaboration",
    text: "Your team sees Sweep progress and new findings as they happen.",
  },
  {
    title: "Fix Pull Requests",
    text: "Get a suggested fix as a pull request. A person reviews and merges it.",
  },
];

export function FeaturePoints() {
  return (
    <ul className="grid w-full gap-8 sm:grid-cols-2 lg:grid-cols-4">
      {POINTS.map((point) => (
        <li key={point.title} className="flex flex-col gap-2 border-t border-border pt-4">
          <Heading level={2} accessibilityLevel={2} className="text-base">
            {point.title}
          </Heading>
          <Text as="p" color="secondary" display="block">
            {point.text}
          </Text>
        </li>
      ))}
    </ul>
  );
}
