#!/usr/bin/env node
// Wave D, D-C2: read flagship stores' promo banners in a real browser.
//
// Some stores draw their announcement bar, hero banner or sale pop-up with
// script (evo's member deal, Tactics' bars), so the plain HTML read in
// promos.py never sees it. This loads the pages `python promos.py
// --capture-targets` lists (homepage plus PROMO_URLS, robots.txt already
// checked), waits briefly for the page to settle, and saves what a shopper
// would see: banner, announcement and dialog text, picture alt text,
// Shopify /discount/ links and the page's visible text. promos.py finds the
// offers in it with the same rules as every other page.
//
// Nothing is clicked, typed or dismissed. A page that answers with a bot
// check, a CAPTCHA or an error status is logged and skipped ("blocked"),
// never worked around. Store text is untrusted: it is only saved, escaped,
// for promos.py's strict patterns.
//
// Usage: node promo_capture.cjs promo_targets.json promo_captures.json

"use strict";

const fs = require("fs");
const path = require("path");

function loadPlaywright() {
  for (const where of [path.join(__dirname, "ci", "node_modules", "playwright"), "playwright"]) {
    try {
      return require(where);
    } catch (error) {
      // try the next place
    }
  }
  throw new Error("playwright is not installed");
}

const SETTLE_MS = 6000; // pop-ups and bars that appear a few seconds after load
const PAGE_TIMEOUT_MS = 30000;
const DELAY_MS = 1500; // between pages, as promos.DELAY
const MAX_BODY = 150000;
const MAX_PART = 3000;
const CHALLENGE = /just a moment|attention required|access denied|are you a (?:robot|human)|verify you are (?:a )?human|captcha|pardon our interruption|request unsuccessful|bot detection|security check/i;

// Runs in the page. Returns the parts a shopper sees, as plain strings.
function collect({ maxBody, maxPart }) {
  const visible = (el) => {
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) return false;
    const box = el.getBoundingClientRect();
    return box.width > 0 && box.height > 0;
  };
  // Adjacent inline elements + <button>COPY CODE</button> glue together in
  // Chromium innerText (e.g. "DISCOUNT CODE: ONEOFFCOPY CODE"). Temporarily
  // separate button boundaries with spaces while reading innerText, then undo.
  const pads = [];
  for (const btn of document.querySelectorAll("button, [role=button]")) {
    if (!btn.parentNode) continue;
    const before = document.createTextNode(" ");
    const after = document.createTextNode(" ");
    btn.parentNode.insertBefore(before, btn);
    btn.parentNode.insertBefore(after, btn.nextSibling);
    pads.push(before, after);
  }
  try {
    const regions = [];
    const seen = new Set();
    const selectors = [
      "[role=dialog]", "[aria-modal=true]", "dialog[open]",
      "[class*=announcement i]", "[id*=announcement i]", "[class*=promo i]", "[id*=promo i]",
      "[class*=banner i]", "[id*=banner i]", "[class*=modal i]", "[class*=popup i]", "[class*=marquee i]",
      "[class*=ticker i]", "[class*=topbar i]", "[class*=top-bar i]", "[class*=hero i]", "header",
    ];
    for (const el of document.querySelectorAll(selectors.join(","))) {
      if (!visible(el)) continue;
      const text = (el.innerText || "").replace(/\s+/g, " ").trim().slice(0, maxPart);
      if (text.length < 4 || seen.has(text)) continue;
      // A container that only repeats a region already kept adds nothing.
      if ([...seen].some((kept) => text.includes(kept) && text.length < kept.length + 40)) continue;
      seen.add(text);
      regions.push(text);
      if (regions.length >= 40) break;
    }
    const alts = [];
    for (const img of document.querySelectorAll("img[alt]")) {
      const alt = (img.getAttribute("alt") || "").replace(/\s+/g, " ").trim();
      const box = img.getBoundingClientRect();
      // Hero and banner pictures sit near the top; product grids further down.
      if (alt.length >= 3 && alt.length <= 300 && box.top < 1600 && visible(img) && !alts.includes(alt)) alts.push(alt);
      if (alts.length >= 40) break;
    }
    // A Shopify /discount/<CODE> link, with the words around it (the banner
    // it sits in says what the code takes off).
    const discounts = [];
    for (const a of document.querySelectorAll("a[href*='/discount/']")) {
      const href = a.getAttribute("href") || "";
      if (discounts.some((d) => d.href === href)) continue;
      const box = a.closest("p,li,section,[class*=banner i],[class*=announcement i],[role=dialog],div") || a;
      const words = [(box.innerText || "").replace(/\s+/g, " ").trim()];
      for (const img of box.querySelectorAll("img[alt]")) words.push(img.getAttribute("alt") || "");
      discounts.push({ href, context: words.join(" ").trim().slice(0, 400) });
    }
    return {
      title: document.title || "",
      regions,
      alts,
      discounts: discounts.slice(0, 20),
      body: (document.body ? document.body.innerText : "").replace(/[ \t]+/g, " ").slice(0, maxBody),
    };
  } finally {
    for (const pad of pads) pad.remove();
  }
}

function escapeText(text) {
  return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function escapeAttr(text) {
  return escapeText(text).replace(/"/g, "&quot;");
}

// The parts as HTML promos.page_text() reads: banners first, each its own
// sentence, then the picture alt text, the page text and discount links.
function asHtml(parts) {
  const out = [];
  for (const region of parts.regions) out.push(`<div>${escapeText(region)} | </div>`);
  for (const alt of parts.alts) out.push(`<img alt="${escapeAttr(alt)}">`);
  out.push(`<main>${escapeText(parts.body)}</main>`);
  // The link's own text is the code from its address, so promos.find()
  // places the code beside the words around the link.
  for (const { href, context } of parts.discounts) {
    const raw = (href.match(/\/discount\/([^?#/"']+)/) || [, ""])[1];
    let code = raw;
    try {
      code = decodeURIComponent(raw);
    } catch (error) {
      // keep it as written
    }
    code = code.toUpperCase();
    out.push(`<p>${escapeText(context)} <a href="${escapeAttr(href)}">${escapeText(code)}</a> | </p>`);
  }
  return out.join("\n");
}

async function capturePage(context, url) {
  const page = await context.newPage();
  try {
    const response = await page.goto(url, { waitUntil: "domcontentloaded", timeout: PAGE_TIMEOUT_MS });
    const status = response ? response.status() : 0;
    if (status === 403 || status === 429 || status === 503) return { blocked: `HTTP ${status}` };
    if (status >= 400) return { blocked: `HTTP ${status}` };
    await page.waitForLoadState("load", { timeout: PAGE_TIMEOUT_MS }).catch(() => {});
    await page.waitForTimeout(SETTLE_MS);
    const parts = await page.evaluate(collect, { maxBody: MAX_BODY, maxPart: MAX_PART });
    if (CHALLENGE.test(parts.title) || (parts.body.length < 2000 && CHALLENGE.test(parts.body))) {
      return { blocked: "bot check" };
    }
    return { html: asHtml(parts), regions: parts.regions.length };
  } finally {
    await page.close().catch(() => {});
  }
}

async function main() {
  const [targetsPath, outPath] = process.argv.slice(2);
  if (!targetsPath || !outPath) {
    console.error("usage: node promo_capture.cjs promo_targets.json promo_captures.json");
    process.exit(2);
  }
  const { user_agent: userAgent, targets = [] } = JSON.parse(fs.readFileSync(targetsPath, "utf8"));
  const stores = {};
  for (const target of targets) stores[target.store] = { status: "error", pages: [] };
  const save = () => fs.writeFileSync(outPath, JSON.stringify({ captured_at: new Date().toISOString(), stores }));
  save(); // every store "error" until read, so a crash part-way still says so
  let browser;
  try {
    const { chromium } = loadPlaywright();
    browser = await chromium.launch();
  } catch (error) {
    console.log(`Browser capture: no browser (${error.message.split("\n")[0]})`);
    return;
  }
  try {
    let first = true;
    for (const target of targets) {
      const context = await browser.newContext({
        userAgent: userAgent || undefined,
        viewport: { width: 1280, height: 900 },
        locale: "en-US",
        timezoneId: "America/Los_Angeles",
      });
      const entry = { status: "ok", pages: [] };
      try {
        for (const url of target.urls || []) {
          if (!first) await new Promise((resolve) => setTimeout(resolve, DELAY_MS));
          first = false;
          let result;
          try {
            result = await capturePage(context, url);
          } catch (error) {
            console.log(`${target.store}: ${url} not read (${error.name || "Error"})`);
            if (url === target.urls[0]) entry.status = "error";
            continue;
          }
          if (result.blocked) {
            console.log(`${target.store}: ${url} skipped (${result.blocked})`);
            if (url === target.urls[0]) {
              entry.status = "blocked";
              break; // a bot check on the homepage: leave the store alone
            }
            continue;
          }
          console.log(`${target.store}: ${url} read (${result.regions} banner regions)`);
          entry.pages.push({ url, html: result.html });
        }
      } finally {
        await context.close().catch(() => {});
      }
      stores[target.store] = entry;
      save();
    }
  } finally {
    await browser.close().catch(() => {});
  }
}

if (require.main === module) {
  main().catch((error) => {
    console.log(`Browser capture failed: ${error.name || "Error"}`);
    process.exitCode = 0; // the promo check carries on with the plain reads
  });
}

module.exports = { asHtml, escapeText, CHALLENGE };
