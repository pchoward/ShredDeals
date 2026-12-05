// Searches that found nothing (owner, 2026-12-05).
import assert from "node:assert/strict";
import { test } from "node:test";
import { client, makeEnv, START } from "./helpers.js";
import { cleanQuery, KEEP_SECONDS, PER_VISITOR_PER_DAY, pruneMisses } from "../src/search_misses.js";

test("a miss counts once per visitor a day, and visitors aren't kept as IPs", async () => {
  const env = makeEnv("mock");
  const clock = { now: START };
  const api = client(env, { clock });
  for (const query of ["Blue Bird  Chain", "blue bird chain"]) {
    assert.equal((await api.call("POST", "/v1/search-miss", { body: { sport: "bmx", query } })).status, 202);
  }
  await api.call("POST", "/v1/search-miss", { body: { sport: "bmx", query: "blue bird chain" },
    headers: { "CF-Connecting-IP": "198.51.100.9" } });
  clock.now += 86400;  // the same visitor the next day counts again
  await api.call("POST", "/v1/search-miss", { body: { sport: "bmx", query: "blue bird chain" } });
  const listed = await api.signed("GET", "/v1/internal/search-misses?since=0");
  assert.equal(listed.status, 200);
  assert.deepEqual(listed.data.misses.map((m) => [m.sport, m.query, m.visitors, m.days]), [["bmx", "blue bird chain", 3, 2]]);
  const { results } = await env.DB.prepare("SELECT visitor FROM search_misses").all();
  assert.ok(results.every((row) => !row.visitor.includes("203.0.113.7")));
});

test("personal-looking queries aren't kept", () => {
  assert.equal(cleanQuery("  Burton   CUSTOM "), "burton custom");
  assert.equal(cleanQuery("me@example.com"), "");
  assert.equal(cleanQuery("call 555-123-4567"), "");
  assert.equal(cleanQuery("www.example.com"), "");
  assert.equal(cleanQuery("a"), "");
  assert.equal(cleanQuery("x".repeat(61)), "");
  assert.equal(cleanQuery("29 x 2.4 tire"), "29 x 2.4 tire");
});

test("misses need the site's origin, a known sport and a signature to read", async () => {
  const env = makeEnv("mock");
  const api = client(env);
  assert.equal((await api.call("POST", "/v1/search-miss", { body: { sport: "bmx", query: "x1" }, origin: "https://evil.example" })).status, 403);
  assert.equal((await api.call("POST", "/v1/search-miss", { body: { sport: "golf", query: "putter" } })).status, 400);
  assert.equal((await api.call("POST", "/v1/search-miss", { body: { sport: "ski", query: "me@example.com" } })).status, 202);
  assert.equal((await env.DB.prepare("SELECT COUNT(*) AS n FROM search_misses").first()).n, 0);
  assert.equal((await api.call("OPTIONS", "/v1/search-miss")).status, 204);
  assert.equal((await api.call("GET", "/v1/internal/search-misses?since=0", { origin: null })).status, 401);
});

test("visitors are rate limited, old misses are forgotten, and it's off without its settings", async () => {
  const env = makeEnv("mock");
  const api = client(env);
  for (let i = 0; i < PER_VISITOR_PER_DAY; i++) {
    assert.equal((await api.call("POST", "/v1/search-miss", { body: { sport: "mtb", query: `query ${i}` } })).status, 202);
  }
  assert.equal((await api.call("POST", "/v1/search-miss", { body: { sport: "mtb", query: "one more" } })).status, 429);
  await pruneMisses(env.DB, START + KEEP_SECONDS + 86400 * 2);
  assert.equal((await env.DB.prepare("SELECT COUNT(*) AS n FROM search_misses").first()).n, 0);
  const off = makeEnv("mock", { PUBLIC_ORIGIN: "" });
  assert.equal((await client(off).call("POST", "/v1/search-miss", { body: { sport: "mtb", query: "x1" } })).status, 503);
});
