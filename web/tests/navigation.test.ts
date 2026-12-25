import assert from "node:assert/strict";
import { test } from "node:test";

import {
  activeScopeId,
  defaultCrumbs,
  hubHref,
  hubIdFrom,
  IN_PROGRESS,
  LINKED,
  MANAGE,
  isActive,
  visibleTo,
  WORKSPACE,
} from "../src/features/shell/navigation.ts";

const labels = (role: "owner" | "operator" | "auditor") =>
  visibleTo([...WORKSPACE, ...MANAGE, ...IN_PROGRESS], role).map((entry) => entry.label);

test("only a Hub Owner is offered owner screens", () => {
  assert.ok(labels("owner").includes("Members"));
  for (const role of ["operator", "auditor"] as const) {
    assert.deepEqual(labels(role), ["Overview", "Activity", "Reports", "Fix Pull Requests", "Assistant"]);
  }
});

test("one menu item is highlighted for each address", () => {
  const active = (pathname: string) =>
    [...WORKSPACE, ...MANAGE, ...IN_PROGRESS].filter((entry) => isActive(pathname, "h1", entry.path)).map((e) => e.label);
  assert.deepEqual(active(hubHref("h1", "")), ["Overview"]);
  assert.deepEqual(active("/hubs/h1/activity"), ["Activity"]);
  // Reached from the Overview, so nothing in the sidebar claims them.
  assert.deepEqual(active("/hubs/h1/findings"), []);
  // Findings are read inside a Sweep, so they have no page of their own in the Hub.
  assert.ok(!LINKED.some((entry) => entry.path === "findings"));
  // Scope and Asset pages highlight their Scope in the nested list instead.
  assert.deepEqual(active("/scopes/s1/members"), []);
  assert.deepEqual(active("/profile"), []);
});

test("the Hub is read from its address", () => {
  assert.equal(hubIdFrom("/hubs/h1/plan"), "h1");
  assert.equal(hubIdFrom("/hubs/new"), null);
  assert.equal(hubIdFrom("/scopes/s1"), null);
});

test("the Scope is found from the address or the breadcrumbs", () => {
  assert.equal(activeScopeId("/scopes/s1/members", []), "s1");
  assert.equal(activeScopeId("/assets/a1", [{ label: "Shop", href: "/scopes/s2" }]), "s2");
  assert.equal(activeScopeId("/profile", []), null);
});

test("a page has breadcrumbs before it has loaded", () => {
  const hub = { id: "h1", name: "Acme" };
  const labels = (path: string) => defaultCrumbs(path, hub).map((crumb) => crumb.label);
  assert.deepEqual(labels("/hubs/h1"), ["Acme"]);
  assert.deepEqual(labels("/hubs/h1/plan"), ["Acme", "Plan and Usage"]);
  assert.deepEqual(labels("/assets/a1"), ["Acme", "Asset"]);
  assert.deepEqual(labels("/profile"), ["Account", "Profile"]);
});
