# ShredDeals architecture (as deployed, December 2026)

This describes the system that runs shreddeals.com today, after the split
catalog migration (#517, #525, #527, #532) and the build-at-deploy change
(#520, #533). It is the release 1.0 architecture document
(`docs/release-1.0-plan.md` §4). Older design notes are linked at the end;
where they disagree with this page, this page and the code win.

## One-paragraph summary

Scheduled GitHub Actions workflows read store sale pages (robots.txt
respected) and **commit data only**: JSON under the repository root (Skate)
or `catalogs/<sport>/`. Every push to `main`, and every scrape or promo run
that finishes, starts **"Pages - Deploy"**, which builds the whole site from
that saved data with `ci/build_site.py`, splits each sport page's deal data
into `catalog.json` / `technical.json` / `sections.json`, checks the result
with `ci/assemble_site.py`, adds landing pages and the sitemap, and publishes
a GitHub Pages artifact. Built pages are never committed. A Cloudflare Worker
(`worker/`, `skatedeals-alerts`) handles alert sign-ups, store newsletters,
"code didn't work" reports and anonymous search-miss counts, backed by D1.

```
 stores (HTTP, robots.txt)                     Cloudflare Worker + D1
        |                                       ^   |  newsletters, promo reports,
  scrape workflows ──► data JSON committed      |   |  search misses, subscribers
  promo-check      ──► promos.json committed ◄──┼───┘  (signed internal GETs)
        |                                       |
        └─ workflow_run ─► Pages - Deploy       |
                            build_site.py       |
                            assemble_site.py    |  page POSTs (subscribe,
                            landing_pages.py    |  promo report, search miss)
                            deploy-pages  ──► shreddeals.com ──┘
```

## 1. Sports and data layout

`sports/__init__.py` defines one `Sport` per catalog: Skate, BMX, Ski, MTB
and Snowboard, plus an Apparel section per sport (`merge_into`) that has its
own scrape but no page of its own. Each sport declares its stores
(`scrapers`), listing rules (`rules`), category chips, search vocabulary,
technical filters (`facets`) and where its files live.

| Sport | Data folder | Public page |
|---|---|---|
| Skate | repository root | `/sale_items_chart.html` |
| BMX, Ski, MTB, Snowboard | `catalogs/<sport>/` | `/<sport>/sale_items_chart.html` |
| Apparel (per sport) | `catalogs/<sport>/apparel/` | merged into that sport's page at build (`sports/apparel_merge.py`) |
| Dirt Jump (1.1) | the MTB and BMX files | a filter on both pages; each page also gets the other sport's dirt jump listings at build (`sports/dirt_jump_merge.py`, `docs/dirt-jump.md`) |
| MTB Shoes (1.1) | `catalogs/mtb/footwear/` | merged into the MTB page at build, under Shoes (`sports/footwear_stores.py`) |

Each data folder holds the same state files:

- `previous_data.json`: the current listings, keyed by `<store>_<part>`,
  **in the stores' own categories** (menu headings are applied at build).
- `price_history.json`: per-listing price history, misses and stock.
- `report_inputs.json`: the change set and other inputs the page needs, so
  the page can be rebuilt without scraping.
- `scrape_health.json`, `feed_summary.json`, `drift_*.json`: per-store health
  and the guards that keep a short read from wiping a store.
- `site_sales.json`: daily listing counts per Skate store (`site_sales.py`).
- `sale_events.json`: sales inferred from price cuts (`sale_events.py`).

Repository-root extras: `promos.json` (store-wide codes),
`sitewide_sales.json` (site-wide offers with their dates) and
`sale_sections.json`. Tactics' product-page specs are cached in
`catalogs/snowboard/tactics_specs.json`.

## 2. Scraping (data in)

| Workflow | What | When (UTC) |
|---|---|---|
| `scrape.yml` "Scraper - Skate" | `python scraper.py` | 07:17, backups to 18:53 |
| `scrape-sports.yml` "Scraper - BMX, Ski, MTB" | `scraper.py --sport <id>` each | 21:37, backups 00:19, 03:23 |
| `scrape-snowboard.yml` | Tactics + snow-shop Shopify sale collections | 05:29, backup 10:51 |
| `scrape-apparel.yml` | every sport's Apparel section (20% minimum), then the MTB Shoes section | 13:11, backup 22:17 |
| `sale-sniffer.yml` | cheap sale signals; starts an extra scrape on a jump | every 2 h |
| `specialist-check.yml` | MTB specialist-shop coverage report | monthly, 2nd |

A backup run exits early when that day's scrape already succeeded (`schedule.py`:
no more than a third of its store/parts failed). All of
these, plus the promo check, share the concurrency group `scrape-<ref>` so
only one pushes at a time; each commits with `git pull --rebase` and retries.

**Run order inside `scraper.py`:** run every store in isolation (a failure
or timeout is recorded in `scrape_health.json` and the store's previous
listings are retained) → tidy names, settle brand spellings, label demo
gear, drop placeholder images → health guards (`health.py`, `pipeline.py`)
→ merge same-name versions into one listing → apply `catalog_scope_exclusions`
(listings dropped at once, without a false "Disappeared") → record misses
(a listing missing one day is carried one day) → update price history,
all-time lows, cross-store matching, site-sale detection → write the data
files. Store parsers are in `stores/` (Skate) and `sports/<sport>/`.

**Catalog protection** (`health.assess_run`, `pipeline.prepare_run`): a
category that fails, or drops by half or more against its recent median,
keeps its previous rows, marked `retained_since`. A drop is a sale that
ended, and its rows leave at once, when the store's whole Shopify feed was
read or when the scraper read at least as many listings as the category
usually keeps (`scraper.listings_read`: listings that reached the filters plus
tiles skipped as full price or a checkout-code badge). Rows are retained for
at most `RETAIN_MAX_DAYS` (2) calendar days in a row; after that the category
shows what the run found and stays a failed read, so price history and
Disappeared are untouched until the next good read. Retained rows are never
Top deals. Why 2 days: in the 30 runs before 2026-12-16, 217 of 236 failure
streaks lasted 1-2 days, and every longer one was a store that had gone or a
sale that had ended (docs/deal-integrity.md).

**Listing rules** (`filters.py`, `sports/rules.py`): only real markdowns
against the store's own regular price, at least 5% and $2 off (decks 10% for
known brands, 15% unknown; apparel 20%). Every listing needs markdown
evidence (`filters.deal_evidence_reason`, policy in `docs/deal-integrity.md`):
a sale page or a "SALE" label alone isn't enough. The deploy's "Check deal
integrity" step (`deal_integrity.py`) refuses a build that publishes a
listing without one.

## 3. Build and deploy (site out)

`.github/workflows/deploy-pages.yml` ("Pages - Deploy") runs on push to
`main`, on completion of any scrape, the promo check or the search-misses
report, and by hand. One deploy at a time (`concurrency: pages`, queued, not
cancelled). It checks out `main` as it is at that moment and records the
commit it built in the run summary.

1. **`ci/build_site.py _site`** with `SHRED_EXTERNAL_DATA: '1'` (on since
   #532). It copies the hand-written static files (CNAME, `_headers`, 404,
   favicons, `robots.txt`, publisher and guide pages), then for each listed
   sport calls `rebuild_page.rebuild` with the saved inputs. If a sport's
   `report_inputs.json` no longer matches its data, the page is built from the
   catalog alone rather than dropped. Then `previews/publish.py` writes the
   homepage shell, `navigation/` (shared `page.js`/CSS, categories, per-sport
   search indexes `search-<sport>.json`, `top-deals.json`) and `discover/`.
   Nothing contacts a store or sends mail.
2. **`page.write_page`** splits each sport page:
   - `history.json`: price history, loaded on demand (unchanged from before).
   - `catalog.json`: the compact deal records (`#catalogJson`).
   - `technical.json`: the technical filter fields and per-listing values.
   - `sections.json`: All-time-low and Disappeared tables.
   The page keeps an empty `<script type="application/json" data-src="…?v=<generated>">`
   for each, so the browser fetches them and a cached HTML page can't pair
   with data from another build. Data files are written before the page.
3. **`ci/assemble_site.py`** copies only allowlisted files
   (`ci/check_artifact.py` `SITE_FILES` + page data files) into `_site` and
   **refuses the deploy** (exit 1, live site left as it is) when:
   - the homepage or a listed sport's page is missing, or a file is a symlink;
   - a page names a data file that is missing, unreadable or not a JSON object;
   - `catalog.json` lacks `items`/`order`, orders a listing it doesn't hold,
     or holds a listing with no name or link;
   - `technical.json` lacks `fields`/`items`, has a filter with no key, or has
     filter values for listings the catalog doesn't hold;
   - a data file's `generated` stamp differs from the `?v=` the page asks for,
     or one page names data from different builds.
4. **`landing_pages.py _site`**: `/<sport>/` hubs and `/<sport>/<heading>/`
   landing pages with Product/Offer JSON-LD, read from the built pages, and
   the full `sitemap.xml` (65 pages, 77 sitemap URLs as of #533).
5. Upload the Pages artifact and deploy; one automatic retry after 45 s for
   GitHub's intermittent "Fetching artifact metadata failed". The sale sniffer
   also re-runs a failed latest deploy (at most twice).

**In the browser** (`page.js`, `previews/navigation.js`,
`previews/skate-bridge.js`): the homepage is a shell that embeds the chosen
sport's page in an iframe. With split data the page fetches its JSON before
indexing rows, and the shell waits for the page's explicit ready signal
before mounting categories and search (#525). A failed fetch (e.g. HTTP 503)
shows an error with "Try again" and keeps the selected URL. Cards, table rows
and the All-time-low/Disappeared tables are built in the browser. URL
parameters, `localStorage` keys and saved views are unchanged by any of this.

**Local builds:** `python ci/build_site.py --checkout` writes inline pages
into the checkout (git ignores them). Tests read a one-off build through
`built_site.py`.

## 4. Promo engine

Store-wide codes change no listed price, so they are shown as notices (the
promo strip and Top deals' promo feed), never as cheaper listings.
`promo-check.yml` ("Promo codes") runs twice a day, shortly before the Skate
and BMX/Ski/MTB scrapes:

- **Store pages** (`promos.py`): each store's homepage plus up to three linked
  sale pages; visible text, page description and Shopify `/discount/<CODE>`
  links. Only store, code, discount and end date are kept, each matched
  against a strict pattern; store wording is never shown. Sign-up, app,
  member, referral and shipping-only codes are left out.
- **Script-drawn banners**: flagship stores (`promos.BROWSER_STORES`) are also
  read in headless Chromium (`promo_capture.cjs`). Bot checks are skipped,
  never worked around.
- **Newsletters**: Cloudflare Email Routing sends `deals@shreddeals.com` to
  the Worker's `email()` handler, which stores (in D1) only mail whose From domain is a
  known store's (`SENDERS` in `worker/src/newsletters.js`). A separate job reads them with a signed
  `GET /v1/internal/newsletters` (`promos.py --fetch-newsletters`).
- **Visitor reports**: the promo strip's "didn't work" button posts
  `/v1/promo-report`; reported codes are read with
  `GET /v1/internal/promo-reports` and stop being listed.

A code not seen on a successful read is dropped; one whose store couldn't be
read is kept up to three days and never past its end date. Each run writes
`promos.json` and `docs/promo-health.md` (`promo_health.py`: near misses,
silent newsletter stores, dropped mail, browser read). A changed
`promos.json` is committed, and the deploy that follows rebuilds every page.
The same run logs offers that cover a store's whole site in
`sitewide_sales.json` (`site_sales.py`), which the "last site-wide sale" lines
read. Price-cut sales (`sale_events.py`) come from the scrape data instead.
It also writes `docs/unread-sales.md` (`unread_sales.py`): sale pages the
stores' homepages link to that no scraper reads, and how many of their
markdowns we don't list.

`sale-completeness.yml` runs once a day on its own lock (`sale_completeness.py`,
2027-01-01). It reads each Shopify store's whole catalog, or its widest sale
collection where the catalog is too big, puts every markdown through every
sport's rules and compares the result with the saved listings. Items missing at
two checks in a row count as missed. It commits `docs/sale-completeness.md` and
its memory, `sale_completeness.json`, and changes nothing on the site.

## 5. Worker, alerts and D1

`worker/` is the Cloudflare Worker `skatedeals-alerts`, deployed by hand with
**"Alerts - Deploy Worker"** (`deploy-worker.yml`, dry run by default; it
applies new D1 migrations, then deploys `main`). `worker-drift.yml` fails
nightly when `main` has `worker/` changes newer than the deployed commit
reported by `GET /v1/health`. Settings come from `worker/write_wrangler_toml.py`
(overridable with `WORKER_<NAME>` repository variables); secrets live on the
Worker. D1 schema: `worker/migrations/0001`–`0005`.

| Route | Who calls it | Purpose |
|---|---|---|
| `/v1/subscribe`, `/v1/verify`, `/v1/link`, `/v1/preferences`, `/v1/subscriber`, `/v1/unsubscribe` | the page | double opt-in alert sign-up and self-service |
| `/v1/promo-report`, `/v1/search-miss` | the page | anonymous counts (HMAC of IP, rate limited) |
| `/v1/internal/routes`, `/v1/internal/deliveries` | `alerts_delivery.py` | HMAC-signed; subscriber rules by opaque route id, then one email per route |
| `/v1/internal/newsletters`, `/v1/internal/promo-reports`, `/v1/internal/search-misses` | promo check, `search_misses.py` | HMAC-signed reads |
| `/v1/webhooks/resend` | Resend | delivery events |
| `/v1/catalog-search` | the page | Shopify live search; inert until Shopify issues keys |
| `/v1/health` | `worker-drift.yml` | deployed commit |

A daily cron (`37 4 * * *`) prunes newsletters, promo reports, search misses
and rate counters. Alert routes fail closed while their settings are
incomplete. **Alert delivery is off** (`ALERTS_DELIVERY_ENABLED` unset), so
sign-ups work but no subscriber mail is sent; `weekly-email.yml` (Fridays
15:23) is gated the same way. The owner's own scrape emails go by SMTP
(`notify.py`, `sports_email.py`). `search-misses.yml` (Mondays 14:41) writes
`docs/search-misses.md` from the Worker's counts.

## 6. CI and checks

**`pr-checks.yml` ("CI - Pull Request Tests")**, on every PR and push:

- `tests`: Python and `page.js` syntax, `ci/build_site.py --checkout`, the
  unified-header review artifact, Worker tests (`node --test`, local SQLite,
  mocked network), and `python -m unittest discover` over every `test_*.py`.
- `preview-build`: `ci/build_preview.py` builds the preview site exactly as
  the deploy does (`build_site.build_page`), plus isolated browser fixtures.
- `browser` (matrix, Playwright Chromium; plan in `ci/browser_plan.cjs`):
  - `navigation`: category navigation, wide and phone widths;
  - `controls`: smoke, sport menus, catalog readiness, sidebar, My stuff,
    publisher pages, colour swatches, promo strip, external data, Explore;
  - `filters`: sport filters, truck fit, multi-store, phone filters;
  - `search`: live catalog search, header search;
  - `audit-wide` / `audit-phone`: `audit_sports.cjs` across every sport.
  Browser groups run Python with no packages installed, so anything a page
  build imports must import `bs4` lazily.
- `preview`: gathers screenshots and timings and requires every group to pass.

`pr-preview-publish.yml` posts the result as one sticky PR comment; it runs
main's copy, never the PR's code. `performance-drift.yml` (daily 10:35) records
page-weight metrics (`ci/performance_metrics.py`, schema 2 counts the split
JSON in initial weight). Codex's strict catalog invariants run on a built
site: `FILTER_SITE=<out> python -m unittest test_filter_invariants`.

## 7. Operational notes and limits

- The nightly store monitor (`docs/monitoring-agent.md`) posts on issue #326.
- A scrape that fails half way still commits what it has; health guards keep
  failed stores' previous listings. The deploy only refuses on missing or
  inconsistent site files, so stale-but-valid data still publishes.
- The deploy builds `main` at run time, which can be newer than the commit
  that triggered it; the run summary names the commit actually built.
- Live Shopify search is parked on Shopify identity verification; alert
  delivery waits on the owner. Affiliate links are not yet added.

## Related documents

- `docs/next-level-plan.md`: tracks 3 (landing pages), 4 (split data) and 8 (deploy).
- `docs/catalog-deploy-review.md`: Codex's split-catalog review and findings.
- `docs/wave-d-promo-engine.md`, `docs/newsletter-inbox.md`: promo engine detail.
- `docs/alerts-backend.md`, `docs/alerts-api.md`, `docs/notifications-architecture.md`: Worker and alerts.
- `docs/browser-ci.md`: browser group details and timings.
- `docs/shreddeals-architecture.md`: the November 2026 navigation prototype (historical).
