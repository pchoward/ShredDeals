// "Didn't work" reports on promo codes (owner, 2026-12-02).
import assert from "node:assert/strict";
import { test } from "node:test";
import { client, makeEnv, START } from "./helpers.js";
import { cleanReport, PER_VISITOR_PER_DAY, prunePromoReports, KEEP_SECONDS } from "../src/promo_reports.js";

test("a report is kept once per visitor and listed with a signed request", async () => {
  const env = makeEnv("mock");
  const api = client(env);
  assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: "skate20" } })).status, 202);
  assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: "SKATE20" } })).status, 202);
  await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: "SKATE20" }, headers: { "CF-Connecting-IP": "198.51.100.9" } });
  const listed = await api.signed("GET", "/v1/internal/promo-reports?since=0");
  assert.equal(listed.status, 200);
  assert.deepEqual(listed.data.reports.map((r) => [r.store, r.code, r.reporters]), [["NHS", "SKATE20", 2]]);
  const { results } = await env.DB.prepare("SELECT reporter FROM promo_reports").all();
  assert.ok(results.every((row) => !row.reporter.includes("203.0.113.7")));
});

test("reports need the site's origin, a valid code and a signature to read", async () => {
  const env = makeEnv("mock");
  const api = client(env);
  assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: "X20" }, origin: "https://evil.example" })).status, 403);
  assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: "<script>" } })).status, 400);
  assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "", code: "SKATE20" } })).status, 400);
  assert.equal((await api.call("GET", "/v1/promo-report")).status, 405);
  assert.equal((await api.call("OPTIONS", "/v1/promo-report")).status, 204);
  assert.equal((await api.call("GET", "/v1/internal/promo-reports?since=0", { origin: null })).status, 401);
  assert.deepEqual(cleanReport({ store: "Dan's Comp", code: " dec526 " }), { store: "Dan's Comp", code: "DEC526" });
});

test("a visitor is rate limited and old reports are forgotten", async () => {
  const env = makeEnv("mock");
  const clock = { now: START };
  const api = client(env, { clock });
  for (let i = 0; i < PER_VISITOR_PER_DAY; i++) {
    assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: `CODE${i}0` } })).status, 202);
  }
  assert.equal((await api.call("POST", "/v1/promo-report", { body: { store: "NHS", code: "LAST10" } })).status, 429);
  await prunePromoReports(env.DB, START + KEEP_SECONDS + 1);
  const { results } = await env.DB.prepare("SELECT COUNT(*) AS n FROM promo_reports").all();
  assert.equal(results[0].n, 0);
});

test("reports are off without the settings they need", async () => {
  const env = makeEnv("mock", { PUBLIC_ORIGIN: "" });
  assert.equal((await client(env).call("POST", "/v1/promo-report", { body: { store: "NHS", code: "SKATE20" } })).status, 503);
});
