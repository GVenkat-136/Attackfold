import assert from "node:assert/strict";
import { test } from "node:test";

import {
  hubHref,
  hubIdFrom,
  IN_PROGRESS,
  isActive,
  visibleTo,
  WORKSPACE,
} from "../src/features/shell/navigation.ts";

const labels = (role: "owner" | "operator" | "auditor") =>
  visibleTo([...WORKSPACE, ...IN_PROGRESS], role).map((entry) => entry.label);

test("only a Hub Owner is offered owner screens", () => {
  assert.ok(labels("owner").includes("Members"));
  for (const role of ["operator", "auditor"] as const) {
    assert.deepEqual(labels(role), ["Overview", "Sweeps", "Findings", "Fix Pull Requests", "Assistant"]);
  }
});

test("one menu item is highlighted for each address", () => {
  const active = (pathname: string) =>
    [...WORKSPACE, ...IN_PROGRESS].filter((entry) => isActive(pathname, "h1", entry.path)).map((e) => e.label);
  assert.deepEqual(active(hubHref("h1", "")), ["Overview"]);
  assert.deepEqual(active("/hubs/h1/findings"), ["Findings"]);
  assert.deepEqual(active("/scopes/s1/members"), ["Overview"]);
  assert.deepEqual(active("/assets/a1"), ["Overview"]);
  assert.deepEqual(active("/profile"), []);
});

test("the Hub is read from its address", () => {
  assert.equal(hubIdFrom("/hubs/h1/plan"), "h1");
  assert.equal(hubIdFrom("/hubs/new"), null);
  assert.equal(hubIdFrom("/scopes/s1"), null);
});
