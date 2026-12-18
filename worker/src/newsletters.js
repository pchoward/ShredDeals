// Store newsletters -> promo codes (owner, 2026-11-27).
//
// Cloudflare Email Routing sends mail for the deals inbox to this Worker's
// `email` handler. A message is kept only when it is addressed to
// NEWSLETTER_INBOX, its From domain is a known store's (SENDERS), and
// Cloudflare's own Authentication-Results says DMARC passed for that domain,
// so a forged "From: jensonusa.com" is dropped. Everything else is dropped
// (each drop is counted by sender domain in `newsletter_drops`, so the promo
// check can name stores whose mail is lost). The store name comes from
// SENDERS, never from the mail. Subscription-confirmation mail from a known
// store is also forwarded to CONFIRM_FORWARD_TO when that is set (Wave D,
// D-C1), so the inbox never has to be routed away from this Worker.
//
// The promo check (promos.py, GitHub Actions) reads stored mail with a signed
// GET /v1/internal/newsletters and finds codes with the same rules it uses on
// store pages. Mail text is data, never instructions.

import { internalSignature, safeEqual } from "./crypto.js";
import { HttpError, json } from "./http.js";

// Sender domain (or a subdomain of it) -> store name.
export const SENDERS = {
  "jensonusa.com": "Jenson USA",
  "danscomp.com": "Dan's Comp",
  "competitivecyclist.com": "Competitive Cyclist",
  "universalcycles.com": "Universal Cycles", // weekly "Special Sheet" (owner, 2026-11-29)
  "45nrth.com": "45NRTH", // owner, 2026-11-29
  "skatewarehouse.com": "SkateWarehouse", // owner, 2026-12-10: its 20% sitewide sale came by email
  // Every store we read (owner, 2026-12-10: deals@ signed up to their lists;
  // docs/newsletter-signups.md). Only DMARC-passing mail from these is kept.
  "187killerpads.com": "187 Killer Pads",
  "7idp.com": "7iDP",
  "7mesh.com": "7mesh",
  "albes.com": "Albe's BMX",
  "alpinestars.com": "Alpinestars",
  "aspenskiandboard.com": "Aspen Ski and Board",
  "bernhelmets.com": "Bern", // current domain (bernunlimited.com redirects here)
  "bernunlimited.com": "Bern",
  "bicyclewarehouse.com": "Bicycle Warehouse",
  "bikemart.com": "Bike Mart",
  "bikesonline.com": "Bikes Online",
  "cambriabike.com": "Cambria",
  "ccs.com": "CCS",
  "christysports.com": "Christy Sports",
  "circuitbmx.com": "Circuit BMX",
  "coloradocyclist.com": "Colorado Cyclist",
  "dakine.com": "Dakine",
  "deathgearproducts.com": "Deathgear",
  "demon-united.com": "Demon", // current domain (demonunited.com redirects here)
  "demonunited.com": "Demon",
  "empirebmx.com": "Empire BMX",
  "endurasport.com": "Endura",
  "evo.com": "evo",
  "evocsports.us": "EVOC",
  "exodusrideshop.com": "Exodus",
  "fanatikbike.com": "Fanatik",
  "fasthouse.com": "Fasthouse",
  "g-form.com": "G-Form",
  "gearwest.com": "Gear West",
  "harobikes.com": "Haro",
  "kaliprotectives.com": "Kali",
  "kineticskateboarding.com": "Kinetic",
  "kinkbmx.com": "Kink",
  "meserollshop.com": "Meseroll",
  "mikesbikes.com": "Mike's Bikes",
  "nhsskatedirect.com": "NHS",
  "peterglenn.com": "Peter Glenn",
  "powersbmx.com": "Powers BMX",
  "raceface.com": "Race Face",
  "shredly.com": "Shredly",
  "skiessentials.com": "Ski Essentials",
  "skipro.com": "Skipro",
  "smithoptics.com": "Smith",
  "socalskateshop.com": "SoCal",
  "sourcebmx.com": "Source BMX US",
  "sourceboards.com": "Sourceboards",
  "sparkysbrands.com": "Sparky's Brands",
  "sparkysdistribution.com": "Sparky's Brands", // corporate sending domain (caught live in newsletter_drops 2026-12-18)
  "skateparkoftampa.com": "SPoT",
  "tactics.com": "Tactics",
  "tgmskateboards.com": "TGM",
  "the-house.com": "The House",
  "thelostco.com": "The Lost Co.",
  "theproskiandride.com": "The Pro Ski and Ride",
  "triple8.com": "Triple 8",
  "troyleedesigns.com": "Troy Lee Designs",
  "utahskis.com": "Utah Ski",
  "willisskiandboard.com": "Willis Ski and Board",
  "worldwidecyclery.com": "Worldwide Cyclery",
  "zeitbike.com": "Zeitbike",
  "zumiez.com": "Zumiez",
};

// Shopify shared sender domains used for store double-opt-in confirmations and
// Shopify Email campaigns when a merchant hasn't configured custom DNS auth
// (e.g. Exodus). NEVER broadly allowlisted: every message MUST pass strict
// shopifyemail.com DMARC (p=reject) AND match an exact numeric store+<shopId>
// pinned to a known retailer below.
export const SHOPIFY_SHARED_DOMAINS = new Set([
  "g.shopifyemail.com",
  "t.shopifyemail.com",
  "shopifyemail.com",
]);

// Immutable Shopify numeric shopId (verified from each storefront's live
// homepage HTML) -> ShredDeals store name.
export const SHOPIFY_SHOPS = {
  "33541947532": "187 Killer Pads",
  "68525588671": "45NRTH",
  "50405802183": "7iDP",
  "55588028598": "7mesh",
  "29939672": "Albe's BMX",
  "25891602490": "Alpinestars",
  "9654642": "Aspen Ski and Board",
  "2793799739": "Bern",
  "2861214": "Bicycle Warehouse",
  "70589284605": "Bike Mart",
  "84740669732": "Bikes Online",
  "51913883831": "CCS",
  "3290234992": "Cambria",
  "457862": "Circuit BMX",
  "76135923952": "Colorado Cyclist",
  "24231411792": "Dakine",
  "7165935673": "Demon",
  "53423210695": "EVOC",
  "55413964887": "Empire BMX",
  "95795183923": "Endura",
  "1818329147": "Exodus",
  "9044132": "Fanatik",
  "2596401": "Fasthouse",
  "67293315349": "G-Form",
  "56476205256": "Gear West",
  "15382827": "Haro",
  "17288637": "Kali",
  "2673063": "Kinetic",
  "2786459757": "Kink",
  "14905954": "Meseroll",
  "1638563907": "Mike's Bikes",
  "52750516381": "NHS",
  "6897043": "Powers BMX",
  "6399688786": "Race Face",
  "78388560145": "SPoT",
  "25083117615": "Shredly",
  "67051356456": "Ski Essentials",
  "56820203697": "Skipro",
  "75180736750": "Smith",
  "22283288640": "Source BMX US",
  "23893049424": "Sourceboards",
  "61155442917": "Sparky's Brands",
  "66041708586": "TGM",
  "1813741668": "The Lost Co.",
  "27477311577": "The Pro Ski and Ride",
  "27902771337": "Triple 8",
  "24855871548": "Troy Lee Designs",
  "58074103867": "Utah Ski",
  "62160011469": "Willis Ski and Board",
  "3497357": "Worldwide Cyclery",
  "22809293": "Zeitbike",
  "67978821782": "evo",
};

export const MAX_RAW = 1_000_000; // bytes; bigger mail is dropped
export const MAX_TEXT = 20_000; // characters of text kept per mail
const MAX_LIST = 600; // ~60 stores mailing near daily (2026-12-10)
export const KEEP_SECONDS = 45 * 86400;
export const DROP_KEEP_SECONDS = 30 * 86400;
const MAX_DROP_ROWS_PER_DAY = 200; // a spam flood can't fill the table
const MAX_EXTRAS = 4000; // characters of HTML-only text (image alt, discount links) added to plain text
const CLOCK_SKEW = 300;

export function storeFor(domain, senders = SENDERS) {
  const host = String(domain || "").toLowerCase().replace(/\.$/, "");
  for (const [known, store] of Object.entries(senders)) {
    if (host === known || host.endsWith("." + known)) return { domain: known, store };
  }
  return null;
}

/** Normalized { address, local, domain } of the address in a From header. */
export function fromAddress(header) {
  const raw = String(header || "").trim();
  const match = raw.match(/<([^<>\s@]+)@([A-Za-z0-9.-]+)>\s*$/) ||
    raw.match(/([^<>\s@]+)@([A-Za-z0-9.-]+)/);
  if (!match) return { address: "", local: "", domain: "" };
  const local = match[1].toLowerCase();
  const domain = match[2].toLowerCase().replace(/\.$/, "");
  return { address: `${local}@${domain}`, local, domain };
}

/** The domain of the first address in a From header. */
export function fromDomain(header) {
  return fromAddress(header).domain;
}

/** True when Authentication-Results shows DMARC passing for `domain`. */
export function dmarcPassed(results, domain) {
  for (const header of [].concat(results || [])) {
    const text = String(header).toLowerCase();
    const found = text.match(/dmarc=pass[^;]*?header\.from=([a-z0-9.-]+)/);
    if (found && (found[1] === domain || found[1].endsWith("." + domain))) return true;
  }
  return false;
}

/**
 * True when Authentication-Results proves the mail came from `domain`:
 * DMARC pass for `domain`, OR (when no DMARC failure occurred, e.g. a small
 * shop with no `_dmarc` DNS record) a passing DKIM signature for `domain`.
 */
export function isAuthenticated(results, domain) {
  if (dmarcPassed(results, domain)) return true;
  const headers = [].concat(results || []).map((h) => String(h).toLowerCase());
  if (headers.some((text) => /\bdmarc=fail\b/.test(text))) return false;
  for (const text of headers) {
    for (const match of text.matchAll(/dkim=pass[^;]*?header\.d=([a-z0-9.-]+)/g)) {
      if (match[1] === domain || match[1].endsWith("." + domain)) return true;
    }
  }
  return false;
}

/**
 * Resolve and cryptographically authenticate a sender from `From:` +
 * Cloudflare `Authentication-Results`.
 *
 * Returns either:
 *   { ok: true, store, domain, via }
 * or:
 *   { ok: false, reason, domain }
 */
export function resolveSender(fromHeader, results, senders = SENDERS, shopifyShops = SHOPIFY_SHOPS) {
  const { local, domain } = fromAddress(fromHeader);
  if (!domain) return { ok: false, reason: "unknown_sender", domain: "" };
  // Path 1: Shopify shared sender (store+<shopId>@[g.|t.]shopifyemail.com).
  // Strictly requires both a pinned numeric shopId AND shopifyemail.com DMARC pass.
  if (SHOPIFY_SHARED_DOMAINS.has(domain)) {
    const shopMatch = local.match(/^store\+(\d{4,15})$/);
    if (!shopMatch) return { ok: false, reason: "unknown_sender", domain };
    const shopId = shopMatch[1];
    const store = shopifyShops[shopId];
    if (!store) return { ok: false, reason: "shopify_unmapped_shop", domain: `shopify:${shopId}` };
    if (!dmarcPassed(results, "shopifyemail.com")) {
      return { ok: false, reason: "not_authenticated", domain: `shopify:${shopId}` };
    }
    return { ok: true, store, domain: `shopify:${shopId}`, via: "shopify_shop_id" };
  }
  // Path 2: Direct retailer domain (or subdomain) in SENDERS.
  const direct = storeFor(domain, senders);
  if (!direct) return { ok: false, reason: "unknown_sender", domain };
  if (!isAuthenticated(results, direct.domain)) return { ok: false, reason: "not_authenticated", domain };
  return { ok: true, store: direct.store, domain: direct.domain, via: "domain" };
}

function headerBlock(raw) {
  const split = raw.search(/\r?\n\r?\n/);
  const head = split < 0 ? raw : raw.slice(0, split);
  const body = split < 0 ? "" : raw.slice(split).replace(/^\r?\n\r?\n/, "");
  const headers = {};
  for (const line of head.replace(/\r?\n[ \t]+/g, " ").split(/\r?\n/)) {
    const colon = line.indexOf(":");
    if (colon > 0) {
      const name = line.slice(0, colon).trim().toLowerCase();
      (headers[name] = headers[name] || []).push(line.slice(colon + 1).trim());
    }
  }
  return { headers, body };
}

function decodeQuotedPrintable(text) {
  const bytes = [];
  const source = text.replace(/=\r?\n/g, "");
  for (let i = 0; i < source.length; i++) {
    if (source[i] === "=" && /^[0-9A-Fa-f]{2}$/.test(source.slice(i + 1, i + 3))) {
      bytes.push(parseInt(source.slice(i + 1, i + 3), 16));
      i += 2;
    } else {
      bytes.push(source.charCodeAt(i) & 0xff);
    }
  }
  return new TextDecoder().decode(new Uint8Array(bytes));
}

function decodeBase64(text) {
  try {
    const binary = atob(text.replace(/[^A-Za-z0-9+/=]/g, ""));
    return new TextDecoder().decode(Uint8Array.from(binary, (c) => c.charCodeAt(0)));
  } catch {
    return "";
  }
}

function attr(tag, name) {
  const found = tag.match(new RegExp("\\s" + name + "\\s*=\\s*(?:\"([^\"]*)\"|'([^']*)'|([^\\s>]+))", "i"));
  return found ? (found[1] ?? found[2] ?? found[3] ?? "") : "";
}

/** A Shopify "/discount/CODE" link's code, or "". */
export function discountCode(href) {
  let url = String(href || "").replace(/&amp;/gi, "&");
  try { url = decodeURIComponent(url); } catch { /* keep as is */ }
  const found = url.match(/\/discount\/([A-Za-z0-9][A-Za-z0-9_-]{1,22}[A-Za-z0-9])(?:[?"'#/&]|$)/);
  return found ? found[1] : "";
}

const INVISIBLE_PADDING = /&shy;|[\u00ad\u200b\u200c\u200d\ufeff\u034f]/gi;
const HTML_ONLY_STUB = /\bsent\s+to\s+you\s+as\s+html[\s-]?only\b|\bview\s+(?:this\s+)?e-?mail\s+in\s+(?:your\s+)?browser\b/i;

/** Image alt text and discount-link codes: what a banner says when it is a picture. */
function htmlExtras(html) {
  const clean = String(html).replace(/<!--[\s\S]*?-->/g, " ");
  const out = [];
  for (const tag of clean.match(/<(?:img|a)\b[^>]*>/gi) || []) {
    const alt = tag.toLowerCase().startsWith("<img") ? attr(tag, "alt").trim() : "";
    if (alt.length > 2) out.push(alt);
    const code = tag.toLowerCase().startsWith("<a") ? discountCode(attr(tag, "href")) : "";
    if (code) out.push(`/discount/${code}`);
  }
  return out;
}

export function htmlToText(html) {
  return String(html)
    .replace(/<!--[\s\S]*?-->/g, " ")
    .replace(/<(script|style|head)[\s\S]*?<\/\1>/gi, " ")
    // A banner that is a picture: its alt text is the offer ("20% OFF SITEWIDE").
    .replace(/<img\b[^>]*>/gi, (tag) => { const alt = attr(tag, "alt").trim(); return alt.length > 2 ? ` ${alt} ` : " "; })
    // A Shopify discount link carries the code; promos.py reads "/discount/CODE".
    .replace(/<a\b[^>]*>/gi, (tag) => { const code = discountCode(attr(tag, "href")); return code ? ` /discount/${code} ` : " "; })
    .replace(/<br\s*\/?>|<\/(p|div|tr|td|li|h\d)>/gi, "\n")
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;/gi, " ").replace(/&amp;/gi, "&").replace(/&lt;/gi, "<").replace(/&gt;/gi, ">")
    .replace(/&quot;/gi, '"').replace(/&#39;|&apos;/gi, "'").replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n)))
    .replace(INVISIBLE_PADDING, "")
    .replace(/[ \t\u00a0]+/g, " ")
    .replace(/\s*\n\s*/g, "\n")
    .trim();
}

/**
 * Strip tracking URL bloat (which reached 88-93% of Dan's Comp & Zumiez plain
 * text, truncating the bottom of mails and htmlExtras) and invisible preheader
 * padding, while preserving Shopify /discount/CODE paths. If a text/plain part
 * contains raw HTML markup (e.g. Christy Sports), convert it cleanly.
 */
export function cleanPlainText(raw) {
  let text = String(raw || "").replace(/\r/g, "");
  if (/<(?:table|tr|td|div|html|body)\b[^>]*>/i.test(text)) {
    text = htmlToText(text);
  }
  const replaceUrl = (url) => {
    const code = discountCode(url);
    return code ? ` /discount/${code} ` : "";
  };
  text = text
    .replace(/\[([^\]]{1,200})\]\((https?:\/\/[^)\s]+)\)/gi, (_, label, url) => `${label}${replaceUrl(url)}`)
    .replace(/\(\s*(https?:\/\/[^)\s]{45,})\s*\)/gi, (_, url) => replaceUrl(url))
    .replace(/https?:\/\/\S{45,}/gi, (url) => replaceUrl(url))
    .replace(INVISIBLE_PADDING, "")
    .replace(/[ \t\u00a0]+/g, " ")
    .replace(/[ \t]*\n[ \t]*/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
  return text;
}

/**
 * Plain text and subject of a raw MIME message. Plain-text parts come first;
 * the HTML part adds what plain text leaves out (image alt text, discount
 * links), or replaces a stub plain part outright (Wave D, D-C1: stores send a
 * one-line text part next to an image-only HTML banner).
 */
export function mailText(raw) {
  const { headers, body } = headerBlock(raw);
  const subject = decodeWords((headers.subject || [""])[0]);
  const plain = [];
  const html = [];
  (function walk(partHeaders, partBody, depth) {
    if (depth > 5) return;
    const type = ((partHeaders["content-type"] || ["text/plain"])[0]).toLowerCase();
    const boundary = (partHeaders["content-type"] || [""])[0].match(/boundary="?([^";]+)"?/i);
    if (type.startsWith("multipart/") && boundary) {
      for (const chunk of partBody.split("--" + boundary[1]).slice(1)) {
        if (chunk.startsWith("--")) break;
        const part = headerBlock(chunk.replace(/^\r?\n/, ""));
        walk(part.headers, part.body, depth + 1);
      }
      return;
    }
    const encoding = ((partHeaders["content-transfer-encoding"] || [""])[0]).toLowerCase();
    let text = partBody;
    if (encoding === "base64") text = decodeBase64(text);
    else if (encoding === "quoted-printable") text = decodeQuotedPrintable(text);
    if (type.startsWith("text/plain")) plain.push(text);
    else if (type.startsWith("text/html")) html.push(text);
  })(headers, body, 0);
  const htmlText = htmlToText(html.join("\n"));
  const plainText = cleanPlainText(plain.join("\n"));
  const isStub = Boolean(htmlText) && (
    htmlText.length > 3 * plainText.length + 200 ||
    (HTML_ONLY_STUB.test(plainText) && plainText.length < 700 && htmlText.length > plainText.length + 120)
  );
  let text;
  if (!plainText) text = htmlText.slice(0, MAX_TEXT);
  else if (isStub) text = (plainText + "\n" + htmlText).slice(0, MAX_TEXT);
  else {
    const extras = [...new Set(htmlExtras(html.join("\n")))].filter((extra) => !plainText.includes(extra));
    if (extras.length) {
      const extrasBlock = extras.join("\n").slice(0, MAX_EXTRAS);
      const room = Math.max(0, MAX_TEXT - extrasBlock.length - 1);
      text = plainText.slice(0, room) + "\n" + extrasBlock;
    } else {
      text = plainText.slice(0, MAX_TEXT);
    }
  }
  return { subject: subject.slice(0, 300), text: text.replace(/\r/g, "").slice(0, MAX_TEXT), headers };
}

function decodeWords(value) {
  return String(value).replace(/=\?[^?]+\?([BbQq])\?([^?]*)\?=/g, (_, kind, data) =>
    kind.toUpperCase() === "B" ? decodeBase64(data) : decodeQuotedPrintable(data.replace(/_/g, " ")));
}

async function sha256(text) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** True when this Worker is set up to take newsletters. */
export function newslettersEnabled(env) {
  return Boolean(env && env.DB && env.DB.prepare && String(env.NEWSLETTER_INBOX || "").includes("@") &&
    String(env.HMAC_SECRET || "").length >= 32);
}

/**
 * The Worker's `email` handler. Returns what happened ("stored", "duplicate"
 * or a reason it was dropped), for tests and logs. Never throws.
 */
export async function receiveEmail(message, env, now = Math.floor(Date.now() / 1000)) {
  try {
    if (!newslettersEnabled(env)) return "disabled";
    const recipient = String(message.to || "").trim().replace(/^<|>$/g, "").toLowerCase();
    if (recipient !== String(env.NEWSLETTER_INBOX).trim().toLowerCase()) return "not_inbox";
    if (Number(message.rawSize || 0) > MAX_RAW) return drop(env, now, fromDomain(message.from), "too_big", "");
    const raw = await new Response(message.raw).text();
    if (raw.length > MAX_RAW) return drop(env, now, fromDomain(message.from), "too_big", "");
    const mail = mailText(raw);
    const results = (message.headers && message.headers.get && message.headers.get("Authentication-Results")) ||
      mail.headers["authentication-results"] || [];
    const resolved = resolveSender((mail.headers.from || [""])[0], results);
    if (!resolved.ok) return drop(env, now, resolved.domain, resolved.reason, mail.subject);
    if (isConfirmation(mail)) await forwardConfirmation(message, env, now, resolved, mail);
    const key = await sha256((mail.headers["message-id"] || [raw])[0]);
    const stored = await env.DB
      .prepare("INSERT OR IGNORE INTO newsletters (message_key, store, received_at, subject, body) VALUES (?, ?, ?, ?, ?)")
      .bind(key, resolved.store, now, mail.subject, mail.text)
      .run();
    return stored.meta && stored.meta.changes === 1 ? "stored" : "duplicate";
  } catch (error) {
    console.log("newsletter dropped:", error && error.name);
    await drop(env, now, fromDomain(message && message.from), "error", "");
    return "error";
  }
}

/** "Confirm your subscription" mail: the owner has to click its link. */
const CONFIRM_SUBJECT = new RegExp(
  "\\b(?:confirm|verify|verification|activate|complete)\\b.{0,40}\\b(?:subscription|e-?mail|sign[\\s-]?up|address|account|opt[\\s-]?in)\\b|" +
  "\\bplease\\s+confirm\\b|\\bdouble[\\s-]?opt[\\s-]?in\\b|\\bone\\s+more\\s+step\\b|\\balmost\\s+(?:subscribed|there)\\b",
  "i",
);
const CONFIRM_BODY = new RegExp(
  "\\b(?:confirm|verify|complete)\\s+(?:your\\s+)?(?:subscription|e-?mail(?:\\s+address)?|sign[\\s-]?up|opt[\\s-]?in)\\b|" +
  "\\byes,?\\s+(?:subscribe\\s+me|i\\s+want\\s+to\\s+subscribe)\\b|" +
  "\\bconfirm\\s+(?:you\\s+want\\s+to\\s+receive|to\\s+subscribe)\\b|" +
  "\\bclick\\s+(?:the\\s+(?:button|link)\\s+below|here)\\s+to\\s+confirm\\b",
  "i",
);

export function isConfirmation(mail) {
  return CONFIRM_SUBJECT.test(mail.subject || "") || CONFIRM_BODY.test(String(mail.text || "").slice(0, 4000));
}

async function forwardConfirmation(message, env, now, sender, mail) {
  const to = String(env.CONFIRM_FORWARD_TO || "").trim();
  if (!to.includes("@")) {
    await drop(env, now, sender.domain, "confirm_unconfigured", mail.subject);
    return;
  }
  if (typeof message.forward !== "function") return;
  try {
    await message.forward(to);
  } catch (error) {
    console.log("confirmation not forwarded:", error && error.name);
    await drop(env, now, sender.domain, "confirm_forward_failed", mail.subject);
  }
}

function printable(text, limit) {
  return String(text || "").replace(/[^\x20-\x7E\u00A0-\uFFFF]/g, " ").replace(/\s+/g, " ").trim().slice(0, limit);
}

/** Counts a dropped mail or forwarding failure by day, sender domain/id and reason; returns the reason. Never throws. */
async function drop(env, now, domain, reason, subject) {
  try {
    const day = Math.floor(now / 86400);
    const host = String(domain || "").toLowerCase().replace(/[^a-z0-9.:-]/g, "").slice(0, 120);
    const updated = await env.DB
      .prepare("UPDATE newsletter_drops SET count = count + 1, last_subject = ?, last_at = ? WHERE day = ? AND from_domain = ? AND reason = ?")
      .bind(printable(subject, 80), now, day, host, reason).run();
    if (!updated.meta || updated.meta.changes !== 1) {
      const row = await env.DB.prepare("SELECT COUNT(*) AS n FROM newsletter_drops WHERE day = ?").bind(day).first();
      if (!row || Number(row.n) < MAX_DROP_ROWS_PER_DAY) {
        await env.DB
          .prepare("INSERT OR IGNORE INTO newsletter_drops (day, from_domain, reason, count, last_subject, last_at) VALUES (?, ?, ?, 1, ?, ?)")
          .bind(day, host, reason, printable(subject, 80), now).run();
      }
    }
  } catch (error) {
    console.log("drop not counted:", error && error.name);
  }
  return reason;
}

/**
 * Checks a signed internal GET (timestamp, single-use nonce, HMAC of the
 * path and query); returns its URL or throws HttpError(401).
 */
export async function verifyInternal(request, env, now) {
  const timestamp = request.headers.get("X-SkateDeals-Timestamp") || "";
  const nonce = request.headers.get("X-SkateDeals-Nonce") || "";
  const signature = request.headers.get("X-SkateDeals-Signature") || "";
  if (!/^\d{10}$/.test(timestamp) || Math.abs(now - Number(timestamp)) > CLOCK_SKEW) throw new HttpError(401, "unauthorized");
  if (!/^[A-Za-z0-9_-]{16,64}$/.test(nonce)) throw new HttpError(401, "unauthorized");
  const url = new URL(request.url);
  const expected = await internalSignature(env.HMAC_SECRET, "GET", url.pathname + url.search, timestamp, nonce, "");
  if (!safeEqual(expected, signature)) throw new HttpError(401, "unauthorized");
  const used = await env.DB.prepare("INSERT OR IGNORE INTO nonces (nonce, expires_at) VALUES (?, ?)")
    .bind(nonce, now + 2 * CLOCK_SKEW).run();
  if (!used.meta || used.meta.changes !== 1) throw new HttpError(401, "unauthorized");
  return url;
}

/** Signed GET /v1/internal/newsletters?since=<unix seconds>: stored mail, newest first. */
export async function listNewsletters(request, env, now = Math.floor(Date.now() / 1000)) {
  if (!newslettersEnabled(env)) return json(503, { error: "service_unavailable" });
  if (request.method !== "GET") return json(405, { error: "method_not_allowed" });
  try {
    const url = await verifyInternal(request, env, now);
    const since = Math.max(0, Number(url.searchParams.get("since") || 0) | 0);
    const { results } = await env.DB
      .prepare("SELECT store, received_at, subject, body FROM newsletters WHERE received_at >= ? ORDER BY received_at DESC LIMIT ?")
      .bind(since, MAX_LIST).all();
    let dropRows = [];
    let dropsTableOk = true;
    try {
      const drops = await env.DB
        .prepare("SELECT from_domain, reason, SUM(count) AS count, MAX(last_at) AS last_at, last_subject FROM newsletter_drops " +
          "WHERE last_at >= ? GROUP BY from_domain, reason ORDER BY count DESC LIMIT 100")
        .bind(since).all();
      dropRows = drops.results || [];
    } catch {
      dropsTableOk = false;
    }
    const commit = String(env.GIT_COMMIT || "").trim();
    return json(200, {
      newsletters: results.map((row) => ({
        store: row.store, received_at: row.received_at, subject: row.subject, text: row.body,
      })),
      drops: dropRows.map((row) => ({
        domain: row.from_domain, reason: row.reason, count: Number(row.count), last_at: row.last_at,
        subject: row.last_subject,
      })),
      meta: {
        confirm_forwarding_configured: String(env.CONFIRM_FORWARD_TO || "").trim().includes("@"),
        drops_table_ok: dropsTableOk,
        senders_count: Object.keys(SENDERS).length,
        shopify_shops_mapped: Object.keys(SHOPIFY_SHOPS).length,
        git_commit: /^[0-9a-f]{7,40}$/.test(commit) ? commit : "",
      },
    });
  } catch (error) {
    if (error instanceof HttpError) return json(error.status, { error: error.code || "unauthorized" });
    return json(500, { error: "internal_error" });
  }
}

/** Daily: forget mail older than KEEP_SECONDS. */
export async function pruneNewsletters(db, now = Math.floor(Date.now() / 1000)) {
  const result = await db.prepare("DELETE FROM newsletters WHERE received_at < ?").bind(now - KEEP_SECONDS).run();
  await db.prepare("DELETE FROM newsletter_drops WHERE last_at < ?").bind(now - DROP_KEEP_SECONDS).run();
  await db.prepare("DELETE FROM nonces WHERE expires_at < ?").bind(now).run();
  return result.meta ? result.meta.changes : 0;
}
