// Store newsletters -> promo strip (owner, 2026-11-27).
import assert from "node:assert/strict";
import { test } from "node:test";
import { API, client, HMAC_SECRET, makeEnv, START } from "./helpers.js";
import { dmarcPassed, fromDomain, mailText, pruneNewsletters, receiveEmail, storeFor } from "../src/newsletters.js";

const INBOX = "deals@shreddeals.example";

function env(overrides = {}) {
  return makeEnv("mock", { NEWSLETTER_INBOX: INBOX, ...overrides });
}

function mail({ from = "Jenson USA <deals@email.jensonusa.com>", auth = "mx.cloudflare.net; dkim=pass; dmarc=pass header.from=email.jensonusa.com", id = "<a1@jensonusa.com>", body } = {}) {
  const text = body || [
    "--b1",
    "Content-Type: text/plain; charset=utf-8",
    "Content-Transfer-Encoding: quoted-printable",
    "",
    "Black Friday: take 20% off everything with code BLACKFRI=",
    "DAY20 at checkout. Ends 12/2.",
    "--b1",
    "Content-Type: text/html; charset=utf-8",
    "",
    "<p>ignored when there is plain text</p>",
    "--b1--",
  ].join("\r\n");
  const raw = [
    `From: ${from}`,
    `To: ${INBOX}`,
    "Subject: =?utf-8?Q?20%_Off_Everything?=",
    `Message-ID: ${id}`,
    'Content-Type: multipart/alternative; boundary="b1"',
    "",
    text,
  ].join("\r\n");
  return {
    from: "bounce@email.jensonusa.com",
    to: INBOX,
    rawSize: raw.length,
    raw: new Response(raw).body,
    headers: new Headers({ "Authentication-Results": auth }),
  };
}

test("parts of a mail", () => {
  assert.equal(fromDomain("Jenson USA <deals@email.jensonusa.com>"), "email.jensonusa.com");
  assert.deepEqual(storeFor("email.jensonusa.com"), { domain: "jensonusa.com", store: "Jenson USA" });
  assert.equal(storeFor("jensonusa.com.evil.example"), null);
  assert.deepEqual(storeFor("e.skatewarehouse.com"), { domain: "skatewarehouse.com", store: "SkateWarehouse" });
  assert.equal(dmarcPassed("x; dmarc=pass (p=reject) header.from=jensonusa.com", "jensonusa.com"), true);
  assert.equal(dmarcPassed("x; dmarc=fail header.from=jensonusa.com", "jensonusa.com"), false);
  const html = mailText('Content-Type: text/html\r\n\r\n<style>.x{}</style><p>Save 15% &amp; more</p>');
  assert.equal(html.text, "Save 15% & more");
});

test("a store's authenticated mail is stored once and listed with a signed request", async () => {
  const e = env();
  assert.equal(await receiveEmail(mail(), e, START), "stored");
  assert.equal(await receiveEmail(mail(), e, START), "duplicate");
  const api = client(e);
  const listed = await api.signed("GET", "/v1/internal/newsletters?since=0");
  assert.equal(listed.status, 200);
  const [entry] = listed.data.newsletters;
  assert.equal(entry.store, "Jenson USA");
  assert.equal(entry.subject, "20% Off Everything");
  assert.match(entry.text, /code BLACKFRIDAY20 at checkout\. Ends 12\/2\./);
  assert.doesNotMatch(entry.text, /ignored/);
});

test("forged, unknown, misaddressed or oversized mail is dropped", async () => {
  const e = env();
  assert.equal(await receiveEmail(mail({ auth: "dmarc=fail header.from=jensonusa.com" }), e, START), "not_authenticated");
  assert.equal(await receiveEmail(mail({ auth: "dmarc=pass header.from=evil.example" }), e, START), "not_authenticated");
  assert.equal(await receiveEmail(mail({ from: "Deals <x@coupons.example>" }), e, START), "unknown_sender");
  assert.equal(await receiveEmail({ ...mail(), to: "other@shreddeals.example" }, e, START), "not_inbox");
  assert.equal(await receiveEmail({ ...mail(), rawSize: 2_000_000 }, e, START), "too_big");
  assert.equal(await receiveEmail(mail(), makeEnv("mock"), START), "disabled"); // no NEWSLETTER_INBOX
  const listed = await client(e).signed("GET", "/v1/internal/newsletters?since=0");
  assert.deepEqual(listed.data.newsletters, []);
});

test("the list needs a valid signature and works without the alert settings", async () => {
  const e = { DB: env().DB, HMAC_SECRET, NEWSLETTER_INBOX: INBOX }; // no MODE, PUBLIC_ORIGIN, RESEND...
  assert.equal(await receiveEmail(mail(), e, START), "stored");
  const api = client(e);
  assert.equal((await api.signed("GET", "/v1/internal/newsletters?since=0", "", { secret: "x".repeat(40) })).status, 401);
  assert.equal((await api.call("GET", "/v1/internal/newsletters?since=0", { origin: null })).status, 401);
  assert.equal((await api.signed("GET", "/v1/internal/newsletters?since=0")).status, 200);
  assert.equal((await api.signed("GET", `/v1/internal/newsletters?since=${START + 1}`)).data.newsletters.length, 0);
});

test("old mail is forgotten", async () => {
  const e = env();
  await receiveEmail(mail(), e, START);
  assert.equal(await pruneNewsletters(e.DB, START + 46 * 86400), 1);
});

// Wave D, D-C1 (owner, 2026-12-13): image banners, discount links, dropped
// mail counted by domain, sign-up confirmations forwarded.
function htmlMail({ plain = "View this email in your browser.", html, from, auth, id = "<w1@jensonusa.com>" } = {}) {
  return mail({
    from, auth, id,
    body: [
      "--b1", "Content-Type: text/plain; charset=utf-8", "", plain,
      "--b1", "Content-Type: text/html; charset=utf-8", "", html,
      "--b1--",
    ].join("\r\n"),
  });
}

test("an image banner's alt text and a discount link survive a stub plain part", async () => {
  const banner = '<table><tr><td><a href="https://www.jensonusa.com/discount/WINTER20?redirect=%2Fsale">' +
    '<img src="https://cdn.example/b.png" alt="20% OFF SITEWIDE - ENDS SUNDAY"></a></td></tr>' +
    "<tr><td><p>Shop the full sale now and save on every bike, part and accessory in the store this weekend.</p></td></tr></table>";
  const { text } = mailText([
    'Content-Type: multipart/alternative; boundary="b1"', "",
    "--b1", "Content-Type: text/plain", "", "View in browser.",
    "--b1", "Content-Type: text/html", "", banner, "--b1--",
  ].join("\r\n"));
  assert.match(text, /20% OFF SITEWIDE - ENDS SUNDAY/);
  assert.match(text, /\/discount\/WINTER20/);
  assert.match(text, /^View in browser\./);
});

test("a full plain part keeps only the extras the HTML adds", () => {
  const plain = "Take 15% off all helmets with code HELMET15 through Sunday. Free shipping on orders over $50 too.";
  const { text } = mailText([
    'Content-Type: multipart/alternative; boundary="b1"', "",
    "--b1", "Content-Type: text/plain", "", plain,
    "--b1", "Content-Type: text/html", "",
    `<p>${plain}</p><img alt="Holiday helmets"><img alt="x"><a href="/discount/HELMET15">Shop</a>`, "--b1--",
  ].join("\r\n"));
  assert.equal(text, plain + "\nHoliday helmets\n/discount/HELMET15");
});

test("HTML comments with old codes and discount links are stripped", () => {
  const { text } = mailText([
    "Content-Type: text/html", "",
    '<!-- <a href="/discount/DEAD20"><img alt="20% OFF WITH CODE DEAD20"></a> --><p>Shop winter gear.</p>',
  ].join("\r\n"));
  assert.doesNotMatch(text, /DEAD20/);
  assert.match(text, /Shop winter gear/);
});

test("dropped mail is counted by day, domain and reason and listed with the mail", async () => {
  const e = env();
  assert.equal(await receiveEmail(mail({ from: "Shop <news@mail.newstore.example>", id: "<u1@x>" }), e, START), "unknown_sender");
  assert.equal(await receiveEmail(mail({ from: "Shop <news@mail.newstore.example>", id: "<u2@x>" }), e, START + 60), "unknown_sender");
  assert.equal(await receiveEmail(mail({ auth: "dmarc=pass header.from=klaviyomail.example", id: "<d1@x>" }), e, START), "not_authenticated");
  const listed = await client(e).signed("GET", "/v1/internal/newsletters?since=0");
  assert.equal(listed.status, 200);
  const byReason = Object.fromEntries(listed.data.drops.map((d) => [d.reason, d]));
  assert.equal(byReason.unknown_sender.domain, "mail.newstore.example");
  assert.equal(byReason.unknown_sender.count, 2);
  assert.equal(byReason.unknown_sender.subject, "20% Off Everything");
  assert.equal(byReason.not_authenticated.domain, "email.jensonusa.com");
  assert.equal(byReason.not_authenticated.count, 1);
});

test("old drop counts are forgotten", async () => {
  const e = env();
  await receiveEmail(mail({ from: "Shop <news@newstore.example>" }), e, START);
  await pruneNewsletters(e.DB, START + 31 * 86400);
  const listed = await client(e).signed("GET", "/v1/internal/newsletters?since=0");
  assert.deepEqual(listed.data.drops, []);
});

test("a known store's sign-up confirmation is forwarded when CONFIRM_FORWARD_TO is set", async () => {
  const forwarded = [];
  const confirm = (overrides, sent = forwarded) => ({
    ...htmlMail({ plain: "Please confirm your subscription to our emails.", html: "<p>Please confirm your subscription to our emails.</p>", ...overrides }),
    forward: async (to) => { sent.push(to); },
  });
  const e = env({ CONFIRM_FORWARD_TO: "owner@example.com" });
  assert.equal(await receiveEmail(confirm({ id: "<c1@jensonusa.com>" }), e, START), "stored");
  assert.deepEqual(forwarded, ["owner@example.com"]);
  // Not a confirmation: not forwarded.
  const sale = { ...mail({ id: "<s9@jensonusa.com>" }), forward: async (to) => { forwarded.push(to); } };
  assert.equal(await receiveEmail(sale, e, START), "stored");
  assert.equal(forwarded.length, 1);
  // Unknown or unauthenticated senders are never forwarded.
  await receiveEmail(confirm({ from: "X <a@phish.example>", id: "<c2@x>" }), e, START);
  await receiveEmail(confirm({ auth: "dmarc=fail header.from=jensonusa.com", id: "<c3@x>" }), e, START);
  assert.equal(forwarded.length, 1);
  // Off unless set; a failing forward never loses the mail.
  const none = [];
  assert.equal(await receiveEmail(confirm({ id: "<c4@jensonusa.com>" }, none), env(), START), "stored");
  assert.deepEqual(none, []);
  const broken = { ...confirm({ id: "<c5@jensonusa.com>" }), forward: async () => { throw new Error("unverified"); } };
  assert.equal(await receiveEmail(broken, e, START), "stored");
});

test("tracking URLs, raw HTML in text/plain, and preheader padding are cleaned without truncating htmlExtras", () => {
  const longTrack = "https://links.e.zumiez.com/u/nrd.php?p=" + "a".repeat(320);
  const bigPlain = Array.from({ length: 65 }, (_, i) => `Deal ${i}: ${longTrack}`).join("\n") +
    "\nShop now (https://shop.example/discount/SAVE20?utm=1234567890123456789012345678901234567890)";
  const { text } = mailText([
    'Content-Type: multipart/alternative; boundary="b1"', "",
    "--b1", "Content-Type: text/plain", "", `&shy;\u200c\u00ad ${bigPlain}`,
    "--b1", "Content-Type: text/html", "", '<img alt="20% OFF SITEWIDE WITH CODE SAVE20"><p>Shop</p>', "--b1--",
  ].join("\r\n"));
  assert.doesNotMatch(text, /links\.e\.zumiez\.com/);
  assert.doesNotMatch(text, /&shy;|\u200c|\u00ad/);
  assert.match(text, /\/discount\/SAVE20/);
  assert.match(text, /20% OFF SITEWIDE WITH CODE SAVE20/);
  // Raw HTML embedded inside text/plain (as seen in Christy Sports) is stripped cleanly.
  const rawHtmlInPlain = mailText('Content-Type: text/plain\r\n\r\n<table><tr><td><img alt="20% OFF">Shop</td></tr></table>');
  assert.doesNotMatch(rawHtmlInPlain.text, /<table|<td/);
  assert.match(rawHtmlInPlain.text, /20% OFF/);
});

test("DKIM-authenticated mail from a shop with no DMARC record is accepted, while dmarc=fail is rejected", async () => {
  const e = env();
  // Deathgear has no _dmarc record (dmarc=none) but valid DKIM for deathgearproducts.com -> stored.
  const ok = mail({
    from: "Deathgear <info@deathgearproducts.com>",
    auth: "mx.cloudflare.net; spf=pass; dkim=pass header.d=deathgearproducts.com; dmarc=none",
    id: "<dg1@deathgearproducts.com>",
  });
  assert.equal(await receiveEmail(ok, e, START), "stored");
  // dmarc=fail must STILL be rejected even if DKIM passed.
  const badFail = mail({
    from: "Deathgear <info@deathgearproducts.com>",
    auth: "mx.cloudflare.net; dkim=pass header.d=deathgearproducts.com; dmarc=fail header.from=deathgearproducts.com",
    id: "<dg2@deathgearproducts.com>",
  });
  assert.equal(await receiveEmail(badFail, e, START), "not_authenticated");
  // Wrong DKIM signing domain must be rejected.
  const badDomain = mail({
    from: "Deathgear <info@deathgearproducts.com>",
    auth: "mx.cloudflare.net; dkim=pass header.d=evil.example; dmarc=none",
    id: "<dg3@deathgearproducts.com>",
  });
  assert.equal(await receiveEmail(badDomain, e, START), "not_authenticated");
});
