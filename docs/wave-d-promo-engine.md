# Wave D: Next-Level Promo & Site-Sale Engine (owner, 2026-12-13)

## Goal
Make ShredDeals' sitewide-sale, checkout-code, and limited-time member-promo coverage trustworthy enough that shoppers never miss major promotions like **SkateWarehouse 20% off sitewide** or **evo `MEMBER30` (30% off 1 full-price item)** — at **$0 recurring cost** and with **zero hallucinated codes**.

## Standing Rules & Lane Boundaries
- **Claude (`D-C1`–`D-C4`):** `worker/src/newsletters.js`, `worker/migrations/`, `promos.py`, `.github/workflows/promo-check.yml`, `top_deals.py`, promo health reports.
- **Antigravity (`D-A1`–`D-A2`):** `page.py` (`_promo_strip`), `page.js`, `mobile.css`, `previews/` Top deals promo UI, published `navigation/` assets.
- **Codex (`D-X1`):** `tests/fixtures/promos/` golden corpus, `ci/` Playwright regression coverage, monitoring assertions.
- **Owner:** Cloudflare Worker deploys / Secrets / AI binding (`env.AI`), newsletter signups, PR merges.
- **Keep unchanged:** URL parameter names, `localStorage` keys (`shreddeals.promo-dismissed`, `shreddeals.promo-strip-collapsed`, `salesscraper2.*`), saved-view format, `#catalogJson` existing keys, and existing `promos.json` keys.

---

## 1. Verified Root Causes (Why Real Sales Were Still Missed)

Audit of `worker/src/newsletters.js`, `promos.py`, `.github/workflows/promo-check.yml`, `page.py`, `page.js`, `mobile.css`, and live Dec 12–13 captures surfaced four systemic bottlenecks:

1. **Newsletter capture drops image banners and silently discards unmatched senders (`worker/src/newsletters.js`):**
   - `mailText()` discards the HTML body whenever any stub `text/plain` part exists (`plain.length ? plain.join("\n") : htmlToText(...)`), and `htmlToText()` strips `<img alt="...">` and `<a href=".../discount/CODE">` links — dropping image-only hero banners completely.
   - `receiveEmail()` silently drops `unknown_sender`, `not_authenticated` (ESP/parent-domain DMARC mismatches), and `too_big` (>1 MB) with zero D1 log, so newly subscribed retailers using alternate sending domains vanish invisibly.
   - Confirming new newsletter signups previously required temporarily routing `deals@shreddeals.com` away from the Worker to Gmail (which caused a Dec 10–12 newsletter gap when left switched).

2. **Store-page capture misses JS banners, modals, image alt text, and dedicated promo URLs (`promos.py`):**
   - `page_text()` strips `<img alt="...">` and `aria-label` text from announcement bars and hero banners.
   - `sale_links()` follows at most 3 guessed links and misses dedicated promo/coupon URLs (e.g. `evo.com/promo-codes`, `tactics.com/info/coupons-and-promo-codes`).
   - Static HTTP fetch cannot see JS-injected announcement bars or promotional modals (e.g. **evo `MEMBER30`**, served via client-side script/modal).

3. **Regex-only rules are brittle on real marketing copy (`promos.py`):**
   - `_NOT_A_SALE` blanket-rejects `member`, `sign up`, `email`, and `texts` — blocking legitimate limited-time free-account events like **evo `MEMBER30`** ("For a limited time, members get up to 30% off one full-price item") alongside generic evergreen welcome codes.
   - `_AUTO_FOR_WHOM` matches `e-?mail` unconditionally even when scanning newsletter bodies.
   - **Intentional exclusions to preserve:** plain catalog markdown banners (e.g. Tactics `"HOLIDAY DEALS: UP TO 75% OFF"` — already reflected in scraped listing prices and tracked in `sale_events.json`), evergreen first-order / welcome / birthday / referral / student / military / ID.me codes, rental discounts (`SEASON25`), Rx-only codes (`GRX30`), gift-card offers, and shipping-only promos.

4. **UI promo strip hides critical context and mis-ranks narrow brands (`page.py`, `page.js`, `mobile.css`):**
   - Chips currently render `SkateWarehouse · 20% off · No code ⓘ`, hiding whether an offer is **`sitewide`**, **`Extra 20% off`**, requires a **`Free account`**, or **`Ends today` / `Ends tomorrow`**.
   - Single-category brands (`G-Form · 30% off`, which only sells Protection/Helmets on Skate) sort ahead of full-line sitewide sales (`SkateWarehouse · 20% off`) even while the shopper is browsing `Skate > Decks`.
   - `Top deals` (`?sport=top`) currently shows zero active sitewide promos.

---

## 2. Zero-Cost 4-Layer Architecture

### Layer 1: High-Recall Capture (`D-C1` Worker + `D-C2` Store Pages)
- **Worker (`D-C1`):**
  - Update `mailText()` to merge `text/plain` + HTML text + extracted `<img alt="...">` + Shopify `/discount/<CODE>` URLs (deduped, capped cleanly).
  - Add D1 table `newsletter_drops(received_at, from_addr, from_domain, reason, subject_snippet)` (30-day TTL, no PII/secrets) and expose an authenticated internal read endpoint so `promo-check.yml` surfaces unmatched sending domains and DMARC drops automatically.
  - Auto-forward double-opt-in / confirmation emails (e.g. subject/link matching `confirm subscription` / `verify your email`) to the owner's forwarding address so the Cloudflare Worker route on `deals@shreddeals.com` never needs to be disabled again.
- **Store Pages (`D-C2`):**
  - Update `page_text()` in `promos.py` to preserve `<img alt="...">` and `aria-label` inside headers, announcement bars, and banners.
  - Add an explicit `PROMO_URLS` map in `promos.py` for dedicated coupon/promo/sale pages on flagship stores (`evo`, `Tactics`, `SkateWarehouse`, `Zumiez`, `CCS`, `Jenson USA`, `Dan's Comp`, `Competitive Cyclist`, `Worldwide Cyclery`, `Christy Sports`, `Peter Glenn`, `Source BMX US`).
  - Add a targeted **headless Playwright capture step** in `.github/workflows/promo-check.yml` (`$0` on public GitHub Actions) for those ~12 flagship retailers: load homepage + `PROMO_URLS`, wait briefly for DOM settle, extract visible announcement bar, hero banner, modal/overlay text, and `<img alt>` text (never bypassing CAPTCHAs or bot challenges — if a store blocks headless fetch, log and skip cleanly).

### Layer 2: Hybrid Deterministic + Free AI Extraction (`D-C3`)
- **Cloudflare Workers AI Free Tier (`$0`, no credit card required):**
  - Cloudflare Workers Free includes **10,000 Neurons/day** and fails closed without billing if exceeded.
  - Run AI extraction **only on new newsletter message IDs or changed banner content hashes** (~50 new emails + changed banners/day ≈ ~30k input + 5k output tokens = **~1,200–1,800 Neurons/day**, ~12–18% of daily free quota on `@cf/mistralai/mistral-small-3.1-24b-instruct` or `@cf/meta/llama-3.3-70b-instruct-fp8-fast`).
  - Output a strict JSON schema: `{offers: [{code, auto, percent, amount, up_to, extra, minimum, reach, applies_to, ends, kind, requirement, categories, evidence_quote}]}`.
- **Hard Deterministic Verification Gate (Zero Hallucinations):**
  Every AI-extracted offer MUST pass Python validation in `promos.py` before entering `promos.json`:
  1. `code` (when non-empty) appears verbatim (case-insensitive token boundary) in the captured text or `/discount/` URL.
  2. `percent`, `amount`, and `minimum` appear verbatim as numerals in the captured text.
  3. `store` matches the allowlisted sender/store domain.
  4. `ends` (when present) is a valid ISO date with `today <= ends <= today + 90d`.
  5. Display strings are always formatted by `promos.describe()` / safe templates — never raw LLM prose.
  6. Deterministic exclusion rules still reject evergreen welcome/first-order, rental, Rx, gift-card, shipping-only, and plain catalog markdown banners.
  7. Explicit **`member_full_price`** carve-out: allow limited-time promotions open to any free store account (e.g. `evo MEMBER30`) when tagged `kind: "member_full_price"` and `requirement: "free_account"`.
  8. On Workers AI error, timeout, or quota cap, fall back cleanly to the deterministic regex extractor.

### Layer 3: Observability & Golden Regression Corpus (`D-C4` + `D-X1`)
- **Daily Promo Health Report (`D-C4`):** Write `docs/promo-health.md` (or append to the Store Monitor summary) after each promo check:
  - Per-subscribed-store last email received date (flags silent stores).
  - Unmatched sender domains / DMARC drops from `newsletter_drops`.
  - **Near-miss emails/banners:** messages containing high-signal keywords (`sitewide`, `promo code`, `use code`, `extra \d+%`, `at checkout`, `member\d+`) that produced 0 offers — so missed promotions are caught within 24 hours.
- **Golden Fixture Corpus (`D-X1`):** Anonymized real HTML/email fixtures under `tests/fixtures/promos/` covering both positive captures and mandatory exclusions so regex/AI changes never regress known cases.

### Layer 4: Shopper-First Banner & Email UX (`D-A1` + `D-A2`)
- **Sport Promo Strip Upgrade (`D-A1`):**
  - Show concise scope directly on chips when space permits (e.g. `20% off sitewide`, `Extra 15% off`, `Up to 30% off`) while preserving the `36–40 px` single-row chip height and zero horizontal page overflow at `1280 px` and `390 px`.
  - Render compact semantic badges for **`Free account`** (`requirement == "free_account"` or `kind == "member_full_price"`) and urgency (**`Ends today`** / **`Ends tomorrow`**, computed live client-side from `data-ends`).
  - Category-aware ordering: when browsing a specific category heading (e.g. `Skate > Decks`), rank `sitewide` offers and offers covering the active category ahead of narrow single-category brand promos (e.g. `G-Form` Protection-only). All offers remain visible in the strip (preserving chip counts, store filtering, and dismissals).
  - Distinct subtle visual tokens for automatic sitewide (warm amber), member full-price (indigo/violet), and code offers (blue), with full light/dark-mode contrast.
- **Top Deals Promo Surfacing (`D-A2`):**
  - Surface active sitewide & high-impact promos on the `Top deals` (`?sport=top`) view once `D-C4` publishes the compact Top deals promo feed (`navigation/top-promos.json` or embedded in `navigation/top-deals.json`).

---

## 3. Additive `promos.json` Data Contract (100% Backwards-Compatible)

All existing keys in `promos.json` remain unchanged (`code`, `auto`, `percent`, `amount`, `up_to`, `tiers`, `reach`, `applies_to`, `minimum`, `ends`, `url`, `store`, `sports`, `source`, `first_seen`, `last_seen`, `extra`).

Wave D adds four **optional** fields. Both UI (`page.py` / `page.js`) and email (`notify.py`) must work identically when these fields are omitted (legacy records):

| Field | Type | Values / Semantics | UI / Email Behavior |
|---|---|---|---|
| `kind` | `string` (optional) | `"sitewide_auto"` \| `"sitewide_code"` \| `"extra_on_sale"` \| `"member_full_price"` \| `"category_or_brand"` \| `"tiered_spend"` | Drives inline scope badge, chip tone, and priority ranking. When omitted, UI infers from `auto`, `tiers`, `reach`, `applies_to`, `extra`, and `minimum`. |
| `requirement` | `string` (optional) | `""` \| `"free_account"` | When `"free_account"`, chip shows a compact `Free account` tag and details popover notes `Free store account required`. |
| `categories` | `string[]` (optional) | ShredDeals heading names (e.g. `["Helmets", "Protection"]`). Empty/omitted = applies across the store's categories on that sport. | Used by `page.py` / `page.js` to prioritize offers relevant to the shopper's active category heading. When omitted, `page.py` can infer store-level heading coverage from the sport's catalog rows. |
| `extracted_by` | `string` (optional) | `"regex"` \| `"workers_ai"` | Internal observability only; never rendered in UI or emails. |

### Top Deals Promo Feed Contract (`navigation/top-deals.json`, `D-C4` ↔ `D-A2`)
`navigation/top-deals.json` may carry an optional top-level **`promos`** array of active promo objects using the exact `promos.json` item schema above (optionally including pre-formatted `headline` and `description` strings; when omitted, `previews/navigation.js` derives both from `percent`, `amount`, `up_to`, `extra`, `tiers`, `reach`, `applies_to`, `minimum`, `ends`, `requirement`, and `kind`):
- When `promos` is absent or empty, `#topPromoStrip` stays cleanly hidden (zero layout shift).
- When `promos` is present, `#topPromoStrip` filters live by the visitor's active Top deals sport pills (`promo.sports`), skips expired (`ends < today`) and dismissed offers, and reuses `shreddeals.promo-dismissed` and `shreddeals.promo-strip-collapsed` (no new `localStorage` keys).

---

## 4. Prioritized Wave D Backlog

| ID | Owner | Priority | Scope & Deliverables |
|---|---|---|---|
| **D-A1** | Antigravity | P0 | Upgrade sport promo strip (`page.py`, `page.js`, `mobile.css`, published `navigation/` assets): inline scope (`sitewide`, `Extra N% off`), `Free account` & `Ends today/tomorrow` tags, category-aware ordering (sitewide + matching heading first), member-offer tone, full `1280 px` / `390 px` & `ci/audit_sports.cjs` compatibility. |
| **D-C1** | Claude | P0 | Worker newsletter capture upgrade (`worker/src/newsletters.js`, migration): combine `text/plain` + HTML + `<img alt>` + `/discount/` links; add D1 `newsletter_drops` log + internal endpoint; auto-forward confirmation emails so `deals@shreddeals.com` stays on the Worker permanently. |
| **D-C2** | Claude | P0 | Store-page capture upgrade (`promos.py`, `.github/workflows/promo-check.yml`): capture `<img alt>`/`aria-label` in `page_text()`, add `PROMO_URLS` map for flagship retailers, and add targeted headless Playwright banner/modal capture for ~12 flagship stores. |
| **D-C3** | Claude | P1 | Free Cloudflare Workers AI (`env.AI`, 10k Neurons/day Free tier) strict-JSON extractor on new emails & changed banners + hard deterministic verbatim validator + `member_full_price` carve-out (`evo MEMBER30`) + additive `promos.json` fields (`kind`, `requirement`, `categories`, `extracted_by`) + regex fallback. |
| **D-C4** | Claude | P1 | Daily `docs/promo-health.md` report (inbox freshness, `newsletter_drops`, near-miss emails/banners) + lightweight active sitewide promos feed for `Top deals` (`top_deals.py` / `navigation/top-deals.json`). |
| **D-A2** | Antigravity | P1 | Render active sitewide & high-impact promos on `Top deals` (`?sport=top`) from `D-C4`'s feed; optionally add subtle verified `sale_events.json` store-sale badges where helpful without clutter. |
| **D-X1** | Codex | P1 | Golden promo regression corpus (`tests/fixtures/promos/`) + Playwright browser regression coverage for inline scope, `Free account`, live urgency (`Ends today`/`Ends tomorrow`), category-aware promo ordering, and Top deals promo strip at `1280 px` & `390 px`. |

---

## 5. Resolution Log

| ID | Status | PR | Verification |
|---|---|---|---|
| Spec | Merged | #506 | Engineering spec + additive `promos.json` contract + lane assignments across `docs/next-level-plan.md`, `docs/antigravity-backlog.md`, `docs/codex-backlog-2026-11-07.md`. |
| D-A1 | Merged | #507 | Upgraded sport promo strip (`page.py`, `page.js`, `mobile.css`, `ci/check_promo_strip.cjs`), including 3-tier sitewide-aware ranking verified at `1280 px` & `390 px` (`10/10` CI green). |
| D-C1 + D-C2 (static) | Merged | #508 | Worker HTML/image-alt/`/discount/` capture, D1 `newsletter_drops` (`0005`), confirmation forwarding, and `PROMO_URLS` coupon-page scan (`test_wave_d_capture.py`, `worker/test/newsletters.test.js`). |
| Member deals (evo) | Merged | #509, #510 | Time-limited `evo` member deals (`kind: "member_full_price"`, `requirement: "free_account"`) live in `promos.json`; newsletter welcome-code filter tightened (`HELLO15`). |
| D-A2 | Merged | #512 | Top deals (`?sport=top`) promo strip UI wired to optional `top-deals.json` `promos` feed + D-A1 evo member popover dedup; ready for `D-C4` data (`10/10` CI green). |
| D-C2 (Playwright) | Merged (owner's go, 2026-12-14) | #513 | Headless read of ~12 flagship stores (`BROWSER_STORES`, `promo_capture.cjs`, `promo-check.yml`): homepage + `PROMO_URLS`, robots.txt checked, bot checks skipped; Tactics' `/info/coupons-and-promo-codes` added (`test_promo_capture.py`). |
| D-C3 | Held (owner call) | — | Cloudflare Workers AI extractor held until owner gives go. |
| D-C4 | In review (Claude) | *(this PR)* | `docs/promo-health.md` written by every promo check (`promo_health.py`: offers, near misses in mail and browser-read banners, silent newsletter stores, Worker `newsletter_drops`, browser read status) + `promos` array in `navigation/top-deals.json` (`top_deals.promo_feed`: store-wide, member, extra-on-sale and 20%+/$25+ offers not limited to one brand, max 12). `test_promo_health.py`. |
| D-X1 | Merged | #511 | Golden promo corpus (`tests/fixtures/promos/cases.json`, `test_promo_corpus.py`) + real `_promo_strip()` fixture & midnight rollover browser checks (`ci/check_promo_strip.cjs`). |
