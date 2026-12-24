import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";

import {
  setPreferences,
  usePreferences,
  type SidebarChoice,
  type ThemeChoice,
} from "../../features/preferences/preferences";
import { InProgressNotice } from "../../features/shell/InProgress";
import { PageHeader } from "../../features/shell/PageHeader";
import { Section } from "../../features/shell/Section";

export function PreferencesPage() {
  const { theme, sidebar } = usePreferences();
  return (
    <>
      <PageHeader title="Preferences" crumbs={[{ label: "Account" }, { label: "Preferences" }]} />
      <Section title="Appearance" description="Saved in this browser.">
        <SegmentedControl label="Theme" value={theme} onChange={(value) => setPreferences({ theme: value as ThemeChoice })}>
          <SegmentedControlItem value="system" label="System" />
          <SegmentedControlItem value="light" label="Light" />
          <SegmentedControlItem value="dark" label="Dark" />
        </SegmentedControl>
      </Section>
      <Section title="Sidebar" description="Automatic collapses it on tablet screens.">
        <SegmentedControl label="Sidebar" value={sidebar} onChange={(value) => setPreferences({ sidebar: value as SidebarChoice })}>
          <SegmentedControlItem value="auto" label="Automatic" />
          <SegmentedControlItem value="open" label="Open" />
          <SegmentedControlItem value="collapsed" label="Collapsed" />
        </SegmentedControl>
      </Section>
      <Section title="Notifications">
        <InProgressNotice
          summary="There are no notifications to set up yet."
          planned={["Choose which events notify you", "Choose email or in the app"]}
        />
      </Section>
    </>
  );
}
