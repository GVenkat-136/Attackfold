import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import { LOGOUT_ALL_PATH, LOGOUT_PATH } from "../src/features/auth/authPaths.ts";
import { loadSession, signOut } from "../src/features/auth/session.ts";

const realFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = realFetch;
});

function answer(status: number, body: unknown = null) {
  globalThis.fetch = async () =>
    new Response(body === null ? null : JSON.stringify(body), { status });
}

test("401 means signed out", async () => {
  answer(401);
  assert.deepEqual(await loadSession(), { status: "signedOut" });
});

test("a signed-in person is returned", async () => {
  answer(200, { user: { name: "A" }, hubs: [] });
  assert.equal((await loadSession()).status, "signedIn");
});

test("a server error or no network is reported as unreachable", async () => {
  answer(502);
  assert.deepEqual(await loadSession(), { status: "unreachable" });
  globalThis.fetch = async () => {
    throw new TypeError("offline");
  };
  assert.deepEqual(await loadSession(), { status: "unreachable" });
});

test("sign-out reports failure instead of pretending", async () => {
  answer(204);
  assert.equal(await signOut(LOGOUT_PATH), "done");
  answer(403);
  assert.equal(await signOut(LOGOUT_PATH), "failed");
});

test("an ended session is not reported as signed out everywhere", async () => {
  answer(401);
  assert.equal(await signOut(LOGOUT_PATH), "done");
  assert.equal(await signOut(LOGOUT_ALL_PATH), "sessionEnded");
});
