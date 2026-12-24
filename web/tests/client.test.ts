import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import { request } from "../src/features/api/client.ts";

const realFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = realFetch;
});

function answer(status: number, body: string | null) {
  globalThis.fetch = async () => new Response(body, { status });
}

test("the server's sentence is shown for a refused request", async () => {
  answer(403, JSON.stringify({ detail: "No access here." }));
  assert.deepEqual(await request("/x"), { ok: false, status: 403, message: "No access here." });
});

test("server errors and bad input get our own wording", async () => {
  answer(500, "traceback with internals");
  const failed = await request("/x");
  assert.ok(!failed.ok && !failed.message.includes("traceback"));
  answer(422, JSON.stringify({ detail: [{ msg: "raw" }] }));
  const invalid = await request("/x", "POST", { name: "" });
  assert.ok(!invalid.ok && invalid.message.startsWith("Check what you entered"));
});

test("an empty success has no data", async () => {
  answer(204, null);
  assert.deepEqual(await request("/x", "DELETE"), { ok: true, data: undefined });
});
