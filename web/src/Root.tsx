import { Theme } from "@astryxdesign/core/theme";
import { neutralTheme } from "@astryxdesign/theme-neutral/built";

import { App } from "./App";
import { usePreferences } from "./features/preferences/preferences";

export function Root() {
  const { theme } = usePreferences();
  return (
    <Theme theme={neutralTheme} mode={theme}>
      <App />
    </Theme>
  );
}
