import assert from "node:assert/strict";
import test from "node:test";

import { matches, needsReason, query, type Filters } from "../src/features/findings/status.ts";
import type { FindingSummary } from "../src/types/api.ts";

const ANY: Filters = { status: "", severity: "", category: "", asset_id: "" };
const finding = { status: "open", severity: "high", scanner: "deps-trivy", asset_id: "a" } as FindingSummary;

test("only dismissing and accepting a risk need a reason", () => {
  assert.deepEqual(
    (["open", "fixed", "accepted_risk", "dismissed"] as const).map(needsReason),
    [false, false, true, true],
  );
});

test("filters match every chosen field", () => {
  assert.ok(matches(finding, ANY));
  assert.ok(matches(finding, { ...ANY, status: "open", category: "deps" }));
  assert.ok(!matches(finding, { ...ANY, status: "fixed" }));
  assert.ok(!matches(finding, { ...ANY, category: "code" }));
  assert.equal(query({ ...ANY, status: "open" }), "status=open");
});
