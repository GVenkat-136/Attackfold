import assert from "node:assert/strict";
import { test } from "node:test";

import { opened, SIDEBAR_SCOPES, sidebarScopes } from "../src/features/shell/scopeList.ts";

const scopes = Array.from({ length: 100 }, (_, at) => ({ id: `s${at}` }));
const ids = (list: { id: string }[]) => list.map((scope) => scope.id);

test("a long list is cut to a few, recently opened first", () => {
  assert.equal(sidebarScopes(scopes, []).length, SIDEBAR_SCOPES);
  assert.deepEqual(ids(sidebarScopes(scopes, ["s90", "gone", "s3"])), ["s90", "s3", "s0", "s1", "s2"]);
});

test("opening a Scope moves it to the front once", () => {
  assert.deepEqual(opened(["a", "b"], "b"), ["b", "a"]);
});
