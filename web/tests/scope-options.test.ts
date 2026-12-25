import assert from "node:assert/strict";
import { test } from "node:test";

import { pickData, splitTags } from "../src/features/scopes/scopeOptions.ts";

test("None is never chosen together with a kind of data", () => {
  assert.deepEqual(pickData(["personal"], ["personal", "none"]), ["none"]);
  assert.deepEqual(pickData(["none"], ["none", "health"]), ["health"]);
});

test("tags come from a comma-separated line", () => {
  assert.deepEqual(splitTags(" web, ,retail ,"), ["web", "retail"]);
});
