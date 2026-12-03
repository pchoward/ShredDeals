// "Didn't work" reports on promo codes (owner, 2026-12-02).
//
// The page's promo strip lets a visitor say a code was refused at checkout:
// POST /v1/promo-report {"store", "code"} from the site's origin. A report is
// kept once per store, code and visitor (an HMAC of the IP, never the IP) and
// visitors are rate limited. The promo check (promos.py, GitHub Actions)
// reads the counts with a signed GET /v1/internal/promo-reports and stops
// listing a reported code. Needs only DB, HMAC_SECRET and PUBLIC_ORIGIN.

import { hmacHex } from "./crypto.js";
import { clientIp, json, readJson, HttpError } from "./http.js";
import { verifyInternal } from "./newsletters.js";

export const KEEP_SECONDS = 60 * 86400;
export const PER_VISITOR_PER_DAY = 20;
const CODE = /^[A-Z0-9][A-Z0-9_-]{1,22}[A-Z0-9]$/;
const MAX_STORE = 60;
const MAX_LIST = 500;

export function reportsEnabled(env) {
  return Boolean(env && env.DB && env.DB.prepare && String(env.HMAC_SECRET || "").length >= 32 &&
    String(env.PUBLIC_ORIGIN || "").startsWith("https://"));
}

function cors(request, env) {
  const origin = request.headers.get("Origin") || "";
  if (!origin || origin !== String(env.PUBLIC_ORIGIN || "").replace(/\/$/, "")) return null;
  return { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "600", Vary: "Origin" };
}

/** {store, code} from a report body, or an HttpError. */
export function cleanReport(body) {
  const store = String((body && body.store) || "").replace(/[^\p{L}\p{N} &'.\-]/gu, "").trim();
  const code = String((body && body.code) || "").trim().toUpperCase();
  if (!store || store.length > MAX_STORE || !CODE.test(code)) throw new HttpError(400, "invalid_report");
  return { store, code };
}

/** POST /v1/promo-report from the site. */
export async function reportPromo(request, env, now = Math.floor(Date.now() / 1000)) {
  if (!reportsEnabled(env)) return json(503, { error: "service_unavailable" });
  const headers = cors(request, env);
  if (!headers) return json(403, { error: "origin_not_allowed" });
  const reply = (status, body) => {
    const response = json(status, body);
    for (const [key, value] of Object.entries(headers)) response.headers.set(key, value);
    return response;
  };
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });
  if (request.method !== "POST") return reply(405, { error: "method_not_allowed" });
  try {
    const { store, code } = cleanReport(await readJson(request));
    const reporter = (await hmacHex(env.HMAC_SECRET, "promo-report:" + clientIp(request))).slice(0, 32);
    const day = Math.floor(now / 86400) * 86400;
    const count = await env.DB.prepare(`INSERT INTO rate_limits (bucket,count,window_start) VALUES (?,1,?)
      ON CONFLICT(bucket) DO UPDATE SET count=CASE WHEN window_start=excluded.window_start THEN count+1 ELSE 1 END,
      window_start=excluded.window_start RETURNING count`).bind("promoReport:" + reporter, day).first();
    if (!count || count.count > PER_VISITOR_PER_DAY) return reply(429, { error: "rate_limited" });
    await env.DB.prepare("INSERT OR IGNORE INTO promo_reports (store, code, reporter, reported_at) VALUES (?, ?, ?, ?)")
      .bind(store, code, reporter, now).run();
    return reply(202, { ok: true });
  } catch (error) {
    if (error instanceof HttpError) return reply(error.status, { error: error.code || "invalid_report" });
    return reply(500, { error: "internal_error" });
  }
}

/** Signed GET /v1/internal/promo-reports?since=<unix seconds>: counts per store and code. */
export async function listPromoReports(request, env, now = Math.floor(Date.now() / 1000)) {
  if (!reportsEnabled(env)) return json(503, { error: "service_unavailable" });
  if (request.method !== "GET") return json(405, { error: "method_not_allowed" });
  try {
    const url = await verifyInternal(request, env, now);
    const since = Math.max(0, Number(url.searchParams.get("since") || 0) | 0);
    const { results } = await env.DB.prepare(`SELECT store, code, COUNT(*) AS reporters,
        MIN(reported_at) AS first_at, MAX(reported_at) AS last_at FROM promo_reports
        WHERE reported_at >= ? GROUP BY store, code ORDER BY last_at DESC LIMIT ?`).bind(since, MAX_LIST).all();
    return json(200, { reports: results.map((row) => ({
      store: row.store, code: row.code, reporters: row.reporters, first_at: row.first_at, last_at: row.last_at,
    })) });
  } catch (error) {
    if (error instanceof HttpError) return json(error.status, { error: error.code || "unauthorized" });
    return json(500, { error: "internal_error" });
  }
}

/** Daily: forget reports older than KEEP_SECONDS. */
export async function prunePromoReports(db, now = Math.floor(Date.now() / 1000)) {
  await db.prepare("DELETE FROM promo_reports WHERE reported_at < ?").bind(now - KEEP_SECONDS).run();
  await db.prepare("DELETE FROM rate_limits WHERE bucket LIKE 'promoReport:%' AND window_start < ?")
    .bind(now - 2 * 86400).run();
}
