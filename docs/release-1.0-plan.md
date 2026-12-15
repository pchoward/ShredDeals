# ShredDeals — Version 1.0 Release Directive

**Approved: December 14, 2026**

## Objective

After several months of development, ShredDeals is transitioning from continuous feature expansion toward its first formal commercial release.

The existing product is sufficiently mature. Our immediate objective is to complete outstanding foundational work, verify production reliability and prepare for affiliate monetization.

## Approved 1.0 Scope

### 1. Complete Wave C — Technical Filtering
- Resolve remaining high-impact filter and classification defects.
- Improve critical retailer specification coverage.
- Complete outstanding MTB and BMX technical filter work.
- Complete cross-sport filter invariants and browser regression tests.
- Establish measurable data coverage baselines.
- Preserve technical accuracy; never invent missing specifications.

### 2. Complete Wave D — Promotion Intelligence
- Reliably capture sitewide sales, checkout codes, clearance promotions and eligible member offers.
- Complete newsletter and browser-based promotion discovery.
- Complete promotion health reporting and Top Deals integration.
- Verify promotion accuracy, expiration handling and eligibility.
- Introduce hybrid AI extraction only if evidence demonstrates that conventional extraction remains insufficient.
- Eliminate the recurring pattern of retailer-specific regex fixes wherever a generalized solution is practical.

### 3. Complete Architecture Modernization
- Finish the external catalog and technical JSON migration.
- Reduce initial HTML payloads.
- Complete artifact-based GitHub Pages deployment.
- Stop committing unnecessary generated site files.
- Preserve existing URLs, saved views, history and browser preferences.
- Prevent redundant catalog data, filtering engines and DOM structures.

### 4. Establish Operational Readiness
- Complete independent end-to-end subscriber lifecycle verification.
- Establish approved performance reference measurements.
- Activate meaningful performance regression notifications.
- Verify store, promotion and filter data coverage monitoring.
- Complete an independent release-readiness audit.
- Update architecture documentation to reflect the actual deployed system.

### 5. Commercial Readiness
- Apply to AvantLink.
- Verify Search Console indexing and Cloudflare analytics.
- Integrate approved affiliate merchants.
- Preserve original retailer URLs for product identity, matching and price history.
- Ensure affiliate commissions never influence deal ranking, prices or filtering.

## Scope Freeze

Do not introduce new sports, major features, new application platforms, unnecessary architectural rewrites or discretionary UI redesigns before version 1.0.

New ideas should be documented in a post-1.0 backlog.

Critical defects affecting deal accuracy, promotion discovery, security, performance or reliability remain eligible for immediate remediation.

## Agent Responsibilities

- **Claude:** Data quality, retailer extraction, promotion engine, backend services, deployment architecture and affiliate integration.
- **Antigravity:** Remaining frontend work, usability, performance and production presentation.
- **Codex:** Independent verification, architecture review, regression protection and release acceptance testing. Codex owns independent operational verification and release acceptance (owner, 2026-12-15).
- **Grok:** Retailer research, newsletter coverage and independent promotion discovery.
- **Owner:** Product decisions, approvals, merchant relationships and final release authorization.

## Release Acceptance

Version 1.0 is complete when the approved scope is implemented, critical defects are resolved, production behavior is independently verified and the owner approves the release.

Update this document as work is completed. Reference corresponding PRs, test results and any accepted limitations.

Do not silently expand the release criteria.

Following release approval, create a formal v1.0.0 GitHub release and transition ShredDeals into an operating, monitoring and growth phase.

## Independent verification record

- [C-X1, #515](https://github.com/pchoward/ShredDeals/pull/515) added filter invariants for all five sports. The strict catalog audit flagged apparel size ordering and a duplicate MTB frameset classification. Recheck with `FILTER_SITE=. python -m unittest test_filter_invariants` before accepting the catalog fixes.
- [C-X2, #518](https://github.com/pchoward/ShredDeals/pull/518) exercised all five filter journeys on a local 1440 px preview from `71848d5`. All five passed. The performance harness completed one trial for all 12 sport and viewport combinations. MTB and Ski now include multi-filter steps and Clear All. The fixed reference, budget approval and notifications remain open.
- [External catalog and Pages review](catalog-deploy-review.md) at `c627198` confirmed the live inline pages and Pages deployment. The local embedded filter matrix passed 5/5 inline and 0/5 with split data. Keep the migration open pending readiness and failure handling, artifact validation and a repeat on the deployment candidate.
- [PR #525](https://github.com/pchoward/ShredDeals/pull/525) (`f7ba114`) independently verified by Codex on a production-scale split build (`SHRED_EXTERNAL_DATA=1`, `72 files / 73.6 MB`): `5/5` five-sport filter matrix and all `8/8` browser scenarios passed across `390 px` mobile and `1440 px` desktop (normal init, delayed `technical.json`, HTTP `503` + Retry recovery, mid-load sport switch, URL/filter preservation; MTB consistently loaded `6,565` records and returned `375` filtered deals including after recovery). Initialization race from `#519` is resolved; production remains inline pending `C-X1` catalog fixes and split-mode rollout approval.
- **Split catalog migration: complete (2026-12-15).** After #528–#530 fixed the C-X1 findings, #532 turned on `SHRED_EXTERNAL_DATA=1` in the Pages deploy. Codex independently verified the live split catalog on `https://shreddeals.com`: all five sports, production data integrity, mobile loading, failure recovery and sport switching.

## Progress log

Updated 2026-12-15 (Claude, Codex, Antigravity), through #534.

- **§1 Wave C:** C-A1 to C-A8 and C-C1 to C-C3 are merged (#468–#470, #472, #478, #479, #483, #485, #489, #493). C-C4 is merged: part 1 (MTB title specs, MTB filter order, #521) and part 2 (BMX title specs, a Race filter, BMX and Snowboard filter order, #523; #522 landed on #521's branch, so #523 carried it to main). Codex's strict catalog invariants findings are fixed (#528: apparel waist sizes, the duplicate MTB frameset, one listing per URL at build, duplicate packs). Tactics' Snowboard Protection page returned non-protective items; #529 and #530 drop them at once with a "catalog scope" reason, so they don't show as Disappeared. #531 fixed the cross-sport search results view and exact-word ranking. #539 reads the BMX store gaps (tire width at Albe's and Source, crank length, bar rise, driver) from more option wordings (bare widths and lengths, a Rise or Driver option, "Color / Size" pairs, `20" x 2.35"`), moves hub spares out of Hubs, and logs `BMX spec gap:` lines with each store's option text for listings still missing a value. The owner's manual BMX scrape (2026-12-15 16:39 UTC) logged 78 gap lines. The next PR reads the wordings they showed (`Black/RHD/9T`, `Chrome/170mm`, `LHD 175mm`, `Black - 29" x 2.35"`, `16" x 2.125"`), which fills 22 listings at Albe's, Source and Powers. It also keeps Meseroll's skateboard wheels off the BMX tab. #540 shows two-word brands that a title starts with in full ("Broken Promises", not "Broken") when the store gives no brand, on every sport. The other gap listings don't state the value anywhere the scraper reads (Onyx's "Rear Pro 28h", "Default Title" race hubs, colour-only tires), so they stay empty. Codex's check of that scrape (2010a64) confirmed tire width 13/35 to 26/35 and bar rise 2/7 to 5/7. The coverage baseline now counts a part's spec filter only for that part type: tubes, crank spindles, tire levers and front hubs no longer count as missing a tire width, crank length or driver. It was re-recorded from 2010a64. Circuit BMX's volume warning (5 listings, median 17) is a real drop: its sale feed lists 73 products, 5 marked down and buyable and 19 marked down but sold out, with no read errors. The 12 missing listings carried over once and leave on the next day's scrape. The owner's BMX scrape after #541 (25caa38, 2026-12-15 17:37 UTC) cut the gap log from 78 lines to 45. Baseline re-recorded from it: driver 13/97 to 27/95, tire width 26/33 to 31/33, crank length 3/3 (new), and Meseroll's two skateboard wheels are off BMX. What's left in the gap log is listings whose store doesn't state the value (42 driver, 2 tire width, 1 bar rise). **BMX store gaps: done.**
- **§2 Wave D:** spec, D-A1, D-A2, D-C1, D-C2, D-C4 and D-X1 are merged (#506–#514, #516). Live browser verification on `https://shreddeals.com` (`1280 px` & `390 px`) confirmed all 7 Top deals promos, sport promo strips, and zero JS runtime errors / zero overflow. D-C3 (AI extraction) is held for the owner. **Next:** check the browser capture (#513) on live retailers.
- **§3 Architecture:** track 8 step 2 is merged (#520); deploy builds every page from saved data and scrapes commit data only. Track 4 (#517), the shell readiness and HTTP `503` retry fix (#525) and the stricter deploy checks (#527) are merged. **The split catalog migration is complete:** #532 turned on `SHRED_EXTERNAL_DATA=1` in `deploy-pages.yml`, and Codex independently verified the live site (all five sports, production data integrity, mobile loading, failure recovery, sport switching). #533 fixed the landing pages build to read the built sport pages (deploy now publishes 65 pages; the sitemap lists 77 URLs). **Next:** architecture documentation for the deployed system.
- **§4 Operations:** Codex owns independent operational verification and release acceptance. The owner approved the [fixed performance reference](performance-drift.md#baselines-and-retention) at `ed7ba44` after 60/60 trials passed. Open: performance notifications, subscriber lifecycle check, release-readiness audit. Alert delivery is still off.
- **§5 Commercial:** AvantLink website verification for application 1699709 passed on 2026-12-15 (#534 added the tag; #546 matched AvantLink's exact text). The application is now in AvantLink staff review. The temporary tag and its CSP host are removed. AvantLink, Search Console and analytics checks are the owner's.
