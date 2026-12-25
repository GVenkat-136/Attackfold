import assert from "node:assert/strict";
import { test } from "node:test";

import { buildEntries, matching } from "../src/features/search/searchItems.ts";

const hub = { id: "h1", name: "Acme", role: "auditor" as const, plan: "pro", trial_ends_at: null };
const scopes = [{ id: "s1", name: "Payments", role: "auditor" as const, criticality: null }];
const assets = [
  { id: "a1", name: "Pay API", kind: "api" as const, target: "https://x.test", verification_status: null, environment: null, exposure: null, category: "api" as const, target_count: 1 },
];
const entries = buildEntries(hub, [hub], scopes, assets);

test("Scopes and Assets are found by name, whatever the case", () => {
  assert.deepEqual(
    matching(entries, "pay").map((item) => [item.auxiliaryData.kind, item.auxiliaryData.href]),
    [["Scope", "/scopes/s1"], ["Asset", "/assets/a1"]],
  );
});

test("owner screens are not offered to others, and unbuilt ones say so", () => {
  assert.deepEqual(matching(entries, "members"), []);
  assert.equal(matching(entries, "assistant")[0]?.auxiliaryData.kind, "Coming Soon");
  // Findings are read inside a Sweep, so search offers no page of them.
  assert.deepEqual(matching(entries, "findings"), []);
});
