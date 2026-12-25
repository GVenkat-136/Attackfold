import assert from "node:assert/strict";
import { test } from "node:test";

import { availableScans } from "../src/features/assets/capabilities.ts";
import { emptyTarget, targetProblem, targetSummary } from "../src/features/assets/targetOptions.ts";
import type { CategoryInfo } from "../src/types/api.ts";

const categories: CategoryInfo[] = [
  {
    category: "web_application",
    kind: "web_app",
    target_types: ["repository", "web"],
    assessments: [
      { name: "Secret Scanning", approach: "source", scan_type: "secrets", available: true },
      { name: "Dynamic Testing", approach: "live", scan_type: "dynamic", available: false },
    ],
  },
];

test("only what is available is offered as working, for source and live apart", () => {
  assert.deepEqual(availableScans(categories, "web_application", true), ["secrets"]);
  assert.deepEqual(availableScans(categories, "web_application", false), []);
});

test("a target is checked before it is sent", () => {
  assert.equal(targetProblem(emptyTarget("web")), "Enter the Web App Address.");
  const cloud = { ...emptyTarget("cloud_account"), address: "123456789012" };
  assert.equal(targetProblem(cloud), "Choose a provider.");
});

test("an Asset with no target is not set up", () => {
  assert.equal(targetSummary({ target: "", target_count: 0 }), "Not set up");
  assert.equal(targetSummary({ target: "a", target_count: 3 }), "a and 2 more");
});
