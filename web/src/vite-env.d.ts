/// <reference types="vite/client" />

declare module "virtual:tech-icons" {
  const icons: Record<string, { light: string; dark: string }>;
  export default icons;
}
