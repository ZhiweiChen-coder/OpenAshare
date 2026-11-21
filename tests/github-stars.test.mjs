import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { fetchGitHubStars } from "../lib/github-stars.ts";

const originalFetch = globalThis.fetch;
const originalTimeout = AbortSignal.timeout;
afterEach(() => { globalThis.fetch = originalFetch; AbortSignal.timeout = originalTimeout; });

test("returns only valid counts from successful JSON", async () => {
  for (const [value, expected] of [[1234, 1234], [0, 0], [-1, null], [1.5, null], [Number.MAX_SAFE_INTEGER + 1, null], ["5", null]]) {
    globalThis.fetch = async () => new Response(JSON.stringify({ stargazers_count: value }));
    assert.equal(await fetchGitHubStars(), expected);
  }
});

test("handles HTTP and JSON errors", async () => {
  globalThis.fetch = async () => new Response("error", { status: 503 });
  assert.equal(await fetchGitHubStars(), null);
  globalThis.fetch = async () => new Response("invalid json");
  assert.equal(await fetchGitHubStars(), null);
});

for (const phase of ["headers", "body"]) {
  test(`aborts slow ${phase}`, async () => {
    let aborted = false;
    AbortSignal.timeout = () => originalTimeout(30);
    globalThis.fetch = (_url, { signal }) => {
      const pending = () => new Promise((_resolve, reject) => signal.addEventListener("abort", () => { aborted = true; reject(signal.reason); }, { once: true }));
      return phase === "headers" ? pending() : Promise.resolve({ ok: true, json: pending });
    };
    // Keep the event loop alive while AbortSignal's unref'ed timer runs.
    const keepAlive = setTimeout(() => {}, 1000);
    try { assert.equal(await fetchGitHubStars(), null); assert.equal(aborted, true); }
    finally { clearTimeout(keepAlive); }
  });
}
