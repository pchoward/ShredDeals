# Next level: plan and split (owner, 2026-12-07)

The owner approved the next-level tracks ("i like all of those lets do it"). Antigravity added its own list the same day. This doc merges the two and proposes who does what, so the owner and Antigravity can adjust before work starts. Lanes are as in `CLAUDE.md`:
- **Claude:** data, stores, scripts, Worker, workflows.
- **Antigravity:** page UI and navigation.
- **Owner:** accounts, approvals, merges.

Standing rules still hold:
- One PR per change; the owner merges.
- Filters stay fully visible.
- Old links, `localStorage` keys and saved views keep working.
- Commissions never change prices, ranking or filters.

**Where we are:** A1–A10 and B1–B6 have landed. The publisher pages, Privacy, Terms, Guides and an 8-URL sitemap are live. There are 1,345 tests, 6 browser CI shards and performance drift tracking.

---

## 1. Revenue: AvantLink, then affiliate links
| Who | Step |
|---|---|
| Owner (now) | Search Console: verify shreddeals.com and submit `sitemap.xml`. Apply to AvantLink (contact alerts@shreddeals.com). Tell Claude which merchants approve. |
| Claude | Map approved merchants to our stores. Add affiliate links at page build from one table (store → link template), off by default per store. Keep the plain store URL for search, matching and history. Add tests that ranking and prices are identical with links on and off. Update `docs/publisher/policy-drafts.md` if anything changes. |
| Later (owner's call) | Other networks (Impact etc.) for stores AvantLink doesn't carry. Each signup needs the owner's approval. |

## 2. Alerts on every sport and a weekly Top deals email (Antigravity's #2)
Already built: the Worker, double opt-in sign-up, unsubscribe, and the delivery job. Delivery is off (`ALERTS_DELIVERY_ENABLED`), and alerts are wired up only on Skate (only `scrape.yml` runs delivery).

| Who | Step |
|---|---|
| Owner | Run **"Alerts - Deploy Worker"** with dry run off (migrations 0003 and 0004). Test Subscribe on a phone. If "The captcha check failed" appears, check that Cloudflare Turnstile allows shreddeals.com and www.shreddeals.com. |
| Claude | Extend the delivery job and watch matching to Ski, Snowboard, MTB and BMX (`scrape-sports.yml`, `scrape-snowboard.yml`, apparel). Add a weekly Top deals email from `navigation/top-deals.json`. Run a dry run that sends to the owner only, then turn on `ALERTS_DELIVERY_ENABLED` when the owner says go. Find the Turnstile cause if the phone test fails. |
| Antigravity | Enable "Alert me" and Subscribe on all five sports (`SKATEDEALS_ALERTS` config on every page). Add a "weekly Top deals" choice in the form. |

## 3. Search traffic: landing pages and real guides (Antigravity's #3; unparked 2026-12-07)
**Landing pages (Claude), done:** `landing_pages.py` runs in **Pages - Deploy** after `ci/assemble_site.py` and writes into the deployed site only (nothing committed):
- `/<sport>/<heading>/` (owner: "yes use /sport/heading/"), e.g. `/mtb/helmets/`, one per menu heading with at least 3 listings: up to 48 of the heading's best deals in the page's default order, a short intro, "See all N with filters" (`/?sport=mtb&type=helmets`), and Product/Offer JSON-LD with real USD prices;
- `/<sport>/`: a hub linking the sport's headings;
- `sitemap.xml`: the fixed pages plus every hub and landing page (72 URLs today).

The listings are each sport page's own catalog data, so their counts match the menus. Slugs come from the heading text ("Wheels & Hubs" → `wheels-hubs`); a renamed heading needs its old slug kept as an alias.

| Who | Step |
|---|---|
| Antigravity | Restyle with the shared template (`body.page-landing`, `publisher.css`). The generator's inline `<style>` is a stand-in. Nav links into the hubs. |
| Claude | Draft the evergreen guides' facts from our own data (truck fit, deck width, ski waist/length, MTB tire and protection sizing) for the owner to read. |
| Owner | Read the guides before they go live; resubmit the sitemap in Search Console after the first deploy. |

## 4. Speed: page weight on MTB and Ski (Antigravity's #1)
MTB is 11 MB, Ski 8.5 MB, Snowboard 4.3 MB and Skate 3.6 MB. `page.js`/`page.css` are inlined into every page, and the full catalog JSON loads before first paint.

| Who | Step |
|---|---|
| Antigravity | Versioned shared `page.js`/`page.css`, cached once across sports. The first 24 server-rendered cards paint first; `#catalogJson`/`#technicalCatalog` load afterwards from versioned files. Target ~150 KB initial HTML. |
| Claude | Move the data readers to the new files, in the same PR or one just before: `search_index.py` (search and card files), `top_deals.py`, `ci/check_artifact.py` allowlist and the brand renames (A10). Antigravity, please name the files and keys first so both sides build against one contract. Track 8 publishes them. |

## 5. "Lowest of N stores" on cards (Antigravity's #4)
| Who | Step |
|---|---|
| Claude | **Done:** each listing in a clean match has `cmp` in `#catalogJson` (later `catalog.json`): `{"n": stores, "low": 1 when this listing is the cheapest (ties too), "gap": dollars}`. When `low` is 1, `gap` is the lead over the next store; otherwise it is how far above the cheapest this listing is. The stores' prices and links are in the existing `offers` list (`cheapest` marks the lowest). `cmp` is left out when a group joins one store twice, mixes genders or ages, or has another currency, so a loose match never shows a pill. |
| Antigravity | A compact pill only where `cmp` exists: "Lowest · N stores" when `cmp.low` is 1, else "At N stores" (Quick view can add "$gap less elsewhere"). The comparison in Quick view comes from `offers`. |

## 6. Top deals as a daily habit page (Antigravity's #5)
| Who | Step |
|---|---|
| Antigravity | Filter pills on Top deals: Sport (All, Skate, Ski, Snowboard, MTB, BMX), Signal (All-time lows, New drops today), and Budget (Under $50, Under $100). |
| Claude | The feed already carries sport, `all_time_low`, `price_drop` and price. Today it holds 24 per sport, 119 in all, which is thin once filtered, so grow it (e.g. 60 per sport) and add a `found` date for "New today". Keep the file small. |

## 7. Measurement
| Who | Step |
|---|---|
| Owner | Turn on Cloudflare Web Analytics for shreddeals.com (free, no cookies) and share the site token, which is public by design. |
| Antigravity | Add the beacon to the shell, sport pages, publisher pages and landing pages. |
| Claude | Add a line to the privacy text. Later, a weekly report on top sports and headings and outbound store clicks, next to `docs/search-misses.md`. |

## 8. Foundation: publish with GitHub Pages deploy
Every scrape commits the built pages: the repo is ~1.1 GB, and PRs conflict on generated files. This also gives track 4's shared, versioned files a clean home.

| Who | Step |
|---|---|
| Claude | **Step 1:** `deploy-pages.yml` + `ci/assemble_site.py` deploy an allowlisted copy of the committed site after every merge, scrape, rebuild and promo run. **Step 2 (done, 2026-12-14):** the deploy builds the pages from data (`ci/build_site.py`; track 4's split files stay off until the shell fix in `docs/catalog-deploy-review.md`), and scrapes stop committing generated pages and navigation files. "Pages - Rebuild Without Scraping" is gone: run Pages - Deploy instead. Old URLs stay the same. |
| Owner | After step 1 merges: Settings → Pages → Source: **GitHub Actions**, then Actions → **Pages - Deploy** → Run workflow once. Check shreddeals.com loads. |

---

## Agreed with Antigravity (2026-12-07)
**Track 4 contract.** These are sibling files of each `sale_items_chart.html`, with keys unchanged:

| File | Holds | Loaded |
|---|---|---|
| `catalog.json` | what `#catalogJson` holds today (`generated`, `items`, `order`, `brandRenames`, …) | preloaded, `?v=<generated>` |
| `technical.json` | what `#technicalCatalog` holds today; Ski, Snowboard, MTB, BMX only | preloaded with `catalog.json` |
| `sections.json` | `{"generated", "atl": [...], "gone": [...]}`, replacing `#atlData` and `#goneData` | only when those sections open |
| `history.json` | unchanged | unchanged |

- **Shared code:** `navigation/page.js`, `page.css`, `mobile.css`, `sport-filters.js` and `skate-bridge.js`, each with `?v=<hash>`.
- **Where data is split:** `build_report_html()` keeps the inline `<script>` blocks; `write_page()` splits them into the files. `page.js` reads an inline block first, then fetches the file.
- **Claude's readers** read the sibling file first, then fall back to the inline block, so either PR can land first: `search_index.py`, `top_deals.py`, `ci/check_artifact.py` (allowlist), and the Disappeared skip in the search index (`sections.json`).
- **Order:** the split lands with or right after track 8, so the three JSON files per sport aren't committed on every scrape. The reader support and shared JS/CSS can land now.

**Track 3.** One template and `publisher.css`, no JS:
- `body.page-prose`: publisher pages and guides.
- `body.page-landing`: landing pages (68ch intro, listing grid up to 1100px; 2 columns at 390px, 3–4 on desktop).
- Claude's generator fills in the title, meta and canonical, JSON-LD, intro, cards, and a "See all N deals with filters →" link.
- **URL:** `/<sport>/<heading>/` (owner, 2026-12-07: "yes use /sport/heading/") (`/mtb/helmets/`, `/skate/decks/`, `/ski/boots/`). Slugs come from the menu heading, e.g. "Wheels & Hubs" becomes `wheels-hubs`. A renamed heading keeps its old slug as an alias.

**Track 5.** Both places:
- **Card:** a one-line pill (~18px, never wraps), e.g. "Lowest · 3 stores" in soft green or "At 3 stores" in slate. Tapping it opens Quick view at the store comparison.
- **Quick view:** the full comparison table.

## Proposed first wave
- **Owner:**
  - Search Console + AvantLink application
  - Worker deploy + phone Subscribe test
  - Cloudflare Web Analytics token
- **Claude, in order:**
  1. Top deals feed growth (6)
  2. Readers for the track 4 files, with inline fallback (4)
  3. Pages deploy (8), which unblocks Antigravity's data split
  4. Across-stores data (5)
  5. Alerts on every sport + weekly email (2)
  6. Landing page generator (3)
- **Antigravity, in order:**
  1. Shared JS/CSS now; the data split with or after track 8 (4)
  2. Alerts UI on every sport (2)
  3. Top deals pills (6)
  4. Across-stores pill (5)
  5. Landing and guide template (3)
  6. Beacon (7)

---

## Wave C: Comprehensive filter audit & revamp (owner, 2026-12-07)
Full audit, sport × category maturity matrix, retailer coverage breakdown, specialist benchmark, root causes, and resolution log: **`docs/wave-c-filter-audit-report.md`**.

Standing rules apply: filters stay fully visible (Tactics-inspired and expanded across all 5 sports), URL parameter names / `localStorage` keys / saved-view formats stay unchanged, and all new technical facets reuse `sports/*/facets.py` + `previews/sport-filters.js` (compatible with Track 4 external JSON and Performance Drift Monitor).

- **Antigravity (`docs/antigravity-backlog.md`, C-A1–C-A4):**
  - **C-A1 (P0):** Unify `section_owners()` in `page.py` so Snowboard stamps `data-for` (fixes `4,690 px` / 25-section `All products` sidebar).
  - **C-A2 (P0):** Fix Skate `Helmets` empty `Size(0)`, `paintCompare` `.was-price` selector, and pass authoritative `row.dataset.part` into `SportSpecFilters`.
  - **C-A3 (P1):** Optimize MTB/Ski filter click latency (`-63.9%` MTB 6-step, `-39.5%` Ski 4-step) with identical production-scale before/after multi-filter benchmarks (`ci/bench_filter_latency.cjs`) for Codex's Performance Drift Monitor.
  - **C-A4 (P1):** Visual proposal first before any sidebar usability refinement; never hide useful filters.
- **Claude (C-C1–C-C4, see `docs/wave-c-filter-audit-report.md` §7):**
  - **C-C1 (P0):** Fix 11 A–Z facet ordering bugs (`sports/facets.py` + `sports/*/facets.py`), dead BMX `Seat Style` (`"Seating"` → `"Seats & Posts"`), Ski `Armada ARV 84 Short Skis` apparel misclassification & `"Women's"` duplicate chip, verbose Ski labels, and lowercase MTB `riding_type`.
  - **C-C2 (P0):** Wire `sports/protection.py` into Snowboard (Helmets/Gloves/Protection currently `0/57`), expand Snowboard `gender`, and share Ski's 4 goggle facets onto Snowboard `Goggles`.
  - **C-C3 (P1):** Ski/Snowboard/Skate retailer coverage chasms, `Poles:pole_length`, Gear West road-helmet bleed & `&reg;` unescaping, Skate brand pollution (`9in`, `1/8in`, `1/4in`, `10in`, `Skate`), Skate `Helmets` cert/MIPS, and dead `Bearings:abec`.
  - **C-C4 (P1):** MTB `Cockpit` specs (`clamp_mm`, `post_diameter_mm`, `stem_length_mm`), `Tires:compound`, `Brakes:mount`/`pistons`, `Suspension:shock_size`, MTB `tubeless`/`tire_width`/`speed` gaps, BMX specs + `Freestyle`/`Race` discipline, and per-heading `ORDER` on MTB, BMX, and Snowboard.
- **Codex (`docs/codex-backlog-2026-11-07.md`, C-X1–C-X2):**
  - **C-X1 (P1):** Cross-sport filter invariant test suite (`test_filter_invariants.py`).
  - **C-X2 (P1):** 5-sport Playwright multi-filter matrix (`ci/check_sport_filters.cjs`) + folding `C-A3`'s MTB/Ski multi-filter latency scenarios (`ci/bench_filter_latency.cjs`) into Performance Drift Monitor (`ci/performance_browser.cjs` / `ci/performance_metrics.py`).

---

## Wave D: Next-Level Promo & Site-Sale Engine (owner, 2026-12-13)
Full architecture, root causes, additive `promos.json` contract, and resolution log: **`docs/wave-d-promo-engine.md`**.

Zero-cost 4-layer upgrade so ShredDeals reliably catches sitewide sales, checkout codes, and limited-time free-account promos (like SkateWarehouse 20% sitewide and evo `MEMBER30`) without hallucinations or recurring API spend (Cloudflare Workers AI Free tier 10k Neurons/day + public GitHub Actions Playwright).

- **Antigravity (`docs/antigravity-backlog.md`, D-A1–D-A2):**
  - **D-A1 (P0):** Upgrade sport promo strip (`page.py`, `page.js`, `mobile.css`): inline scope (`sitewide`, `Extra N% off`), `Free account` & live `Ends today/tomorrow` tags, category-aware ordering (sitewide + matching category ahead of narrow single-category brands like G-Form on Skate Decks), keeping single-row `36–40 px` chips at `1280 px` and `390 px`.
  - **D-A2 (P1):** Surface active sitewide promos on `Top deals` (`?sport=top`) once `D-C4` publishes the feed.
- **Claude (`docs/wave-d-promo-engine.md`, D-C1–D-C4):**
  - **D-C1 (P0):** Worker capture upgrade (`worker/src/newsletters.js`): merge `text/plain` + HTML + `<img alt>` + `/discount/` links; log rejected/unmatched senders in D1 `newsletter_drops`; auto-forward confirmation emails.
  - **D-C2 (P0):** Store-page capture (`promos.py` + `promo-check.yml`): capture `<img alt>`/`aria-label`, add explicit `PROMO_URLS`, and run targeted headless Playwright banner/modal capture for ~12 flagship retailers.
  - **D-C3 (P1):** Free Cloudflare Workers AI strict-JSON extractor on new emails & changed banners + hard deterministic verbatim-match validator + `member_full_price` carve-out (`evo MEMBER30`) + additive `promos.json` fields (`kind`, `requirement`, `categories`, `extracted_by`) + regex fallback.
  - **D-C4 (P1):** Daily `docs/promo-health.md` report (silent stores, `newsletter_drops`, near-miss emails/banners) + Top deals active sitewide promos feed.
- **Codex (`docs/codex-backlog-2026-11-07.md`, D-X1):**
  - **D-X1 (P1):** Golden promo fixture corpus (`tests/fixtures/promos/`) + Playwright regression coverage for inline scope, `Free account`, urgency pills, category-aware ordering, and Top deals promo strip.



