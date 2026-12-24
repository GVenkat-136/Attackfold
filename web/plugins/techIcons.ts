import type { Plugin } from "vite";

type IconData = Record<string, { svg: { light: string; dark: string } }>;

/** Logos shown on the site. Each name must exist in tech-stack-icons. */
const NAMES = [
  "github",
  "gitlab",
  "bitbucket",
  "docker",
  "kubernetes",
  "python",
  "typescript",
  "react",
];

const ID = "virtual:tech-icons";

function dataUri(svg: string): string {
  const withNamespace = svg.includes("xmlns=")
    ? svg
    : svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
  return `data:image/svg+xml,${encodeURIComponent(withNamespace)}`;
}

/** Ships only the chosen logos. The package's component bundles all of them. */
export function techIcons(data: IconData): Plugin {
  return {
    name: "tech-icons",
    resolveId: (id) => (id === ID ? `\0${ID}` : undefined),
    load(id) {
      if (id !== `\0${ID}`) return undefined;
      const picked = NAMES.map((name) => {
        const icon = data[name];
        if (!icon) throw new Error(`tech-stack-icons has no icon named "${name}"`);
        return [name, { light: dataUri(icon.svg.light), dark: dataUri(icon.svg.dark) }];
      });
      return `export default ${JSON.stringify(Object.fromEntries(picked))};`;
    },
  };
}
