import assert from "node:assert/strict";
import { test } from "node:test";

import { outcome } from "../src/features/sweeps/labels.ts";

test("no findings never reads like not finished or failed", () => {
  const texts = (["queued", "running", "failed", "finished"] as const).map((status) =>
    outcome({ status, finding_count: 0 }),
  );
  assert.equal(new Set(texts).size, 4);
  assert.equal(texts[3], "No secrets found");
  assert.equal(outcome({ status: "finished", finding_count: 1 }), "1 finding");
});
