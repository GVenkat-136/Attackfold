import assert from "node:assert/strict";
import { test } from "node:test";

import { availableScans } from "../src/features/assets/capabilities.ts";
import type { CategoryInfo } from "../src/types/api.ts";

const categories: CategoryInfo[] = [
  {
    category: "code_project",
    kind: "repository",
    assessments: [
      { name: "Secret Scanning", approach: "source", scan_type: "secrets", available: true },
      { name: "Later", approach: "source", scan_type: null, available: false },
    ],
  },
];

test("only what is available is offered as working", () => {
  assert.deepEqual(availableScans(categories, "repository"), ["secrets"]);
  assert.deepEqual(availableScans(categories, "web_app"), []);
});
