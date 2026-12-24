import { createRequire } from "node:module";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

import { techIcons } from "./plugins/techIcons.ts";

const require = createRequire(import.meta.url);

export default defineConfig(() => {
  return {
    // The single .env at the repo root. Only VITE_ values reach the browser.
    envDir: "..",
    server: {
      port: 4700,
      strictPort: true,
      // The API is served from the web app's address, so cookies stay same-origin.
      proxy: { "/api": "http://127.0.0.1:4701" },
    },
    preview: { port: 4700, strictPort: true },
    plugins: [react(), tailwindcss(), techIcons(require("tech-stack-icons/icons.json"))],
  };
});
