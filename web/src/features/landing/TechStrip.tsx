import { Heading } from "@astryxdesign/core/Heading";
import { Text } from "@astryxdesign/core/Text";
import icons from "virtual:tech-icons";

const LOGOS = [
  { name: "github", label: "GitHub" },
  { name: "gitlab", label: "GitLab" },
  { name: "bitbucket", label: "Bitbucket" },
  { name: "docker", label: "Docker" },
  { name: "kubernetes", label: "Kubernetes" },
  { name: "python", label: "Python" },
  { name: "typescript", label: "TypeScript" },
  { name: "react", label: "React" },
];

export function TechStrip() {
  return (
    <section aria-labelledby="tech-heading" className="flex flex-col items-center gap-4">
      <Heading level={2} id="tech-heading" className="text-base">
        Tools Your Team May Already Use
      </Heading>
      <ul className="flex flex-wrap justify-center gap-6">
        {LOGOS.map(({ name, label }) => (
          <li key={name}>
            <picture>
              <source media="(prefers-color-scheme: dark)" srcSet={icons[name]?.dark} />
              <img src={icons[name]?.light} alt={label} title={label} className="h-8 w-8" />
            </picture>
          </li>
        ))}
      </ul>
      <Text as="p" type="supporting" color="secondary" justify="center" display="block">
        Logos belong to their owners. No partnership or endorsement is implied.
      </Text>
    </section>
  );
}
