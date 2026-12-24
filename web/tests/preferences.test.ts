import assert from "node:assert/strict";
import { test } from "node:test";

import { parsePreferences } from "../src/features/preferences/preferences.ts";

test("saved choices are read back", () => {
  assert.deepEqual(parsePreferences('{"theme":"dark","sidebar":"collapsed"}'), {
    theme: "dark",
    sidebar: "collapsed",
  });
});

test("missing or damaged values fall back to the defaults", () => {
  for (const raw of [null, "", "not json", "null", '{"theme":"pink","sidebar":5}']) {
    assert.deepEqual(parsePreferences(raw), { theme: "system", sidebar: "auto" });
  }
});
