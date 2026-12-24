import assert from "node:assert/strict";
import { test } from "node:test";

import { readSignInError } from "../src/features/auth/signInError.ts";

test("no error code means no error", () => {
  assert.equal(readSignInError(""), null);
});

test("an unverified email gets its own message", () => {
  assert.match(readSignInError("?auth_error=unverified_email")!.title, /not verified/);
});

test("an unknown code never appears in the message", () => {
  const error = readSignInError("?auth_error=<script>alert(1)</script>")!;
  assert.doesNotMatch(error.title + error.description, /script/);
});
