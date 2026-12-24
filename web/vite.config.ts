import { createRequire } from "node:module";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

import { techIcons } from "./plugins/techIcons";

const require = createRequire(import.meta.url);

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, "..", "VITE_");
  return {
    // The single .env at the repo root. Only VITE_ values reach the browser.
    envDir: "..",
    server: {
      port: 4700,
      strictPort: true,
      // Lets the dev build check whether the sign-in route exists yet.
      proxy: { "/api": env.VITE_API_URL || "http://localhost:4701" },
    },
    preview: { port: 4700, strictPort: true },
    plugins: [react(), tailwindcss(), techIcons(require("tech-stack-icons/icons.json"))],
  };
});
