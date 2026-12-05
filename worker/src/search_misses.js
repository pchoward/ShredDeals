// Searches that found nothing on the site (owner, 2026-12-05).
//
// When a visitor's search finds no deal in any sport, the page posts
// {"sport", "query"} to POST /v1/search-miss from the site's origin. A miss is
// counted once per day, sport, query and visitor; the visitor is an HMAC of
// the IP and the day (never the IP, and not linkable across days), and
// visitors are rate limited. A query that looks like an email address or a
// phone number isn't stored. The weekly report (search_misses.py, GitHub
// Actions) reads counts with a signed GET /v1/internal/search-misses and lists
// only queries several visitors typed. Needs DB, HMAC_SECRET, PUBLIC_ORIGIN.

import { hmacHex } from "./crypto.js";
import { clientIp, json, readJson, HttpError } from "./http.js";
import { verifyInternal } from "./newsletters.js";

export const KEEP_SECONDS = 90 * 86400;
export const PER_VISITOR_PER_DAY = 60;
const SPORTS = new Set(["skate", "ski", "snowboard", "mtb", "bmx", "top"]);
const MAX_QUERY = 60;
const MAX_LIST = 1000;

export function missesEnabled(env) {
  return Boolean(env && env.DB && env.DB.prepare && String(env.HMAC_SECRET || "").length >= 32 &&
    String(env.PUBLIC_ORIGIN || "").startsWith("https://"));
}

/** The query as it's counted, or "" when it shouldn't be kept. */
export function cleanQuery(text) {
  const query = String(text || "").normalize("NFKC").toLowerCase().replace(/[\u0000-\u001f]/g, " ")
    .replace(/\s+/g, " ").trim();
  if (query.length < 2 || query.length > MAX_QUERY) return "";
  if (/@|https?:|www\./.test(query)) return "";           // email addresses and links
  if (/\d[\d\s().-]{8,}\d/.test(query)) return "";          // phone and card numbers
  return query;
}

function cors(request, env) {
  const origin = request.headers.get("Origin") || "";
  if (!origin || origin !== String(env.PUBLIC_ORIGIN || "").replace(/\/$/, "")) return null;
  return { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "600", Vary: "Origin" };
}

/** POST /v1/search-miss from the site. */
export async function reportMiss(request, env, now = Math.floor(Date.now() / 1000)) {
  if (!missesEnabled(env)) return json(503, { error: "service_unavailable" });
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
    const body = await readJson(request);
    const sport = String((body && body.sport) || "");
    if (!SPORTS.has(sport)) throw new HttpError(400, "invalid_miss");
    const query = cleanQuery(body && body.query);
    if (!query) return reply(202, { ok: true });  // not kept, and no hint why
    const day = Math.floor(now / 86400);
    const visitor = (await hmacHex(env.HMAC_SECRET, `search-miss:${day}:${clientIp(request)}`)).slice(0, 32);
    const count = await env.DB.prepare(`INSERT INTO rate_limits (bucket,count,window_start) VALUES (?,1,?)
      ON CONFLICT(bucket) DO UPDATE SET count=CASE WHEN window_start=excluded.window_start THEN count+1 ELSE 1 END,
      window_start=excluded.window_start RETURNING count`).bind("searchMiss:" + visitor, day * 86400).first();
    if (!count || count.count > PER_VISITOR_PER_DAY) return reply(429, { error: "rate_limited" });
    await env.DB.prepare("INSERT OR IGNORE INTO search_misses (day, sport, query, visitor) VALUES (?, ?, ?, ?)")
      .bind(day, sport, query, visitor).run();
    return reply(202, { ok: true });
  } catch (error) {
    if (error instanceof HttpError) return reply(error.status, { error: error.code || "invalid_miss" });
    return reply(500, { error: "internal_error" });
  }
}

/** Signed GET /v1/internal/search-misses?since=<unix seconds>: visitors per sport and query. */
export async function listMisses(request, env, now = Math.floor(Date.now() / 1000)) {
  if (!missesEnabled(env)) return json(503, { error: "service_unavailable" });
  if (request.method !== "GET") return json(405, { error: "method_not_allowed" });
  try {
    const url = await verifyInternal(request, env, now);
    const since = Math.floor(Math.max(0, Number(url.searchParams.get("since") || 0) | 0) / 86400);
    const { results } = await env.DB.prepare(`SELECT sport, query, COUNT(*) AS visitors, COUNT(DISTINCT day) AS days,
        MAX(day) AS last_day FROM search_misses WHERE day >= ? GROUP BY sport, query
        ORDER BY visitors DESC, last_day DESC LIMIT ?`).bind(since, MAX_LIST).all();
    return json(200, { misses: results.map((row) => ({
      sport: row.sport, query: row.query, visitors: row.visitors, days: row.days, last_day: row.last_day * 86400,
    })) });
  } catch (error) {
    if (error instanceof HttpError) return json(error.status, { error: error.code || "unauthorized" });
    return json(500, { error: "internal_error" });
  }
}

/** Daily: forget misses older than KEEP_SECONDS. */
export async function pruneMisses(db, now = Math.floor(Date.now() / 1000)) {
  await db.prepare("DELETE FROM search_misses WHERE day < ?").bind(Math.floor((now - KEEP_SECONDS) / 86400)).run();
  await db.prepare("DELETE FROM rate_limits WHERE bucket LIKE 'searchMiss:%' AND window_start < ?")
    .bind(now - 2 * 86400).run();
}
