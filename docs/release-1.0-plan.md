# ShredDeals — Version 1.0 Release Directive

**Approved: December 14, 2026**

## Final owner decision

**The 1.0 milestone is closed.** The owner approved technical acceptance and authorized [ShredDeals v1.0.0](https://github.com/pchoward/ShredDeals/releases/tag/v1.0.0). These decisions supersede earlier pending items in the verification record.

- **ShredDeals Operations** will investigate why Cloudflare Web Analytics still reports zero visits after the configuration correction. This does not block release.
- **Public alerts** remain in staging with the allowlist enabled. Production activation is deferred to 1.1.
- **ShredDeals Growth** will revisit AvantLink in several months. AvantLink declined the application because of limited traffic and website maturity. The owner accepted the Google Search Console configuration. Indexing continues under Growth.

Development moves to 1.1 alongside ShredDeals Operations, ShredDeals Growth, and AI Engineering Orchestration.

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
- **Alert overlay & signed-in signup retests (#557, #558): closed (2026-12-16).** Grok independently verified #557 (loading overlay / first-load verification dialog) and #558 in production: signed-in signup honors a different email address, preserves existing alerts, and returns the privacy-safe response.
- **Final 1.0 release acceptance audit (2026-12-16, Antigravity at `90dedb6`, plus PR #559):**
  - *Live production (`https://shreddeals.com`, `1440 px` & `390 px`, read-only):* All five sports and Top deals loaded cleanly via split JSON with zero uncaught `pageerror`s and zero mobile horizontal overflow — Skate `2,103` (Trucks `93` with `0` Tactics full-price items; Wheels `80` with the 1 Tactics listing at `18% off`), Ski `5,387`, Snowboard `2,614`, MTB `6,545`, BMX `953`, Top deals `top 60 of 278` with live promo banners. 100% of sampled cards across all five sports displayed verified markdowns (`↓ X%`, Was/Now). Verified direct bookmark redirect (`/snowboard/sale_items_chart.html` → `/?sport=snowboard`, #549), global cross-sport search (`"hip"` → `See all 48 results`, exact `19 MTB + 17 BMX + 5 Ski + 3 Snowboard + 4 Skate = 48` + working sport pills, #531), multi-filter journeys + Clear All (MTB Tires `1,190 → 620 → 380 → 1,190`; Ski Skis `1,003 → 192 → 64 → 5,387`), crawlable landing pages (`/mtb/` `200`, `/mtb/helmets/` `200` with 48 listings, #533), and mobile `390 px` Skate, MTB, and Subscribe modal layout.
  - *Deal integrity, retention & strict invariants (#550–#552):* `test_deal_integrity`, `test_catalog_protection`, `test_coverage_baseline`, and `FILTER_SITE=... test_filter_invariants` (`4/4`) passed on a local `SHRED_EXTERNAL_DATA=1` split build (`72 files, 75.0 MB`). Both local verification and live `Pages - Deploy` #49833651479 confirmed `Every published listing shows a regular price at least 5% above its price.` and `Retained = 0` across all five sports (201 pre-#551 Skate rows in saved `previous_data.json` are excluded at build time and clear on the next Skate scrape).
  - *Monitoring (stores, promos, filter coverage):* `Pages - Deploy` #49833651479 reported `No drops against docs/coverage-baseline.json` (`17,774` published listings vs `17,791` baseline) and `65 landing and hub pages, sitemap with 77 URLs`. Scheduled scrapers (`Skate`, `BMX/Ski/MTB`, `Snowboard`, `Apparel`), `Promo codes` (`56/56` store pages, `9/9` browser reads, `0` blocked, `84` mails in 45 days, `9` live offers in `docs/promo-health.md`), `Alerts - Check Worker Deployment`, `Alerts - Weekly Top deals email`, `Search misses report`, and `Scraper - Flash Sale Check` are all green; per-sport `drift_report.json` actively tracks watch/action items (`Tactics` 1-run `empty_catalog_drop` watch; `Circuit BMX` volume drop).
  - *Performance history & notifications (#545, #559):* Reviewed approved split reference `ed7ba44` (`60/60` trials, `EPYC 9V45`) against scheduled split run `49721490206` (`60/60` trials, `EPYC 7763`). Payloads stayed within `-2.2%` to `+1.4%` and `dom_nodes`/`js_heap_bytes` within `-0.2%` to `+0.9%`, while runner CPU rotation shifted wall-clock timings `+31%`–`+39%`. PR #559 enables empirical `median + 6×MAD` nonblocking regression warnings (CPU-independent for payloads, DOM, and heap; strictly CPU-matched for timings) plus PR-level reference payload checks with zero arbitrary ms thresholds (`16/16` tests green; `0` false alarms replaying `49721490206` vs `ed7ba44`).
  - *Subscriber unsubscribe, data deletion & mobile (`390 px`):* Worker tests `75/75` passed (including RFC 8058 one-click unsubscribe, `DELETE /v1/subscriber`, bounce/complaint suppression, and retention cleanup); Python alert suites (`test_alerts_contract`, `test_alerts_every_sport`, `test_alerts_delivery`, `test_alerts_ui`, `test_alerts_entry`) passed (`33/33` + contract/sport checks); `ci/check_external_data.cjs` passed at `1280 px` and `390 px`. Direct `390 px` mobile Playwright verification against the Worker's `GET /v1/unsubscribe?token=...` confirmed scanner-safe GET, zero horizontal overflow (`42 px` tap target), and POST atomic deletion of all four D1 tables (`subscribers`, `rules`, `tokens`, `deliveries` = `0`, zero PII retained; `alerts_delivery.py` removes unsubscribed route journals).

## Progress log

Updated 2026-12-16 (Claude, Codex, Grok, Antigravity), through #559.

- **§1 Wave C:** Complete. C-A1 to C-A8, C-C1 to C-C4, strict catalog invariants (#528–#530), cross-sport search (#531), coverage baselines & deploy check (#536, #544), and BMX store gaps (#539–#541) are merged and verified.
- **§2 Wave D:** Complete. Spec, D-A1, D-A2, D-C1, D-C2, D-C4, D-X1 (#506–#514, #516), and browser-only promo retention (#538) are merged and verified live (`56/56` store pages, `9/9` browser reads, `9` live offers). D-C3 (AI extraction) remains held for owner decision.
- **§3 Architecture:** Complete. Build-at-deploy (#520), external split data (#517, #525, #527, #532), crawlable landing pages & sitemap (#533), direct catalog bookmark routing (#549), deal integrity & retention protection (#550–#552), and deployed architecture docs (`docs/architecture.md`, #535) are merged and live.
- **§4 Operations:** Complete. PR #559 merged. Approved split performance reference `ed7ba44` (#545), empirical dispersion-based performance regression notifications (#559), store/promo/coverage monitoring, subscriber lifecycle checks (#543, #553–#555, #557–#558, Grok live retests, mobile email-footer unsubscribe & D1 deletion verification), and final independent 1.0 acceptance audit are complete. Public delivery is deferred to 1.1.
- **§5 Commercial:** AvantLink website verification passed (#534, #546, #547). The subsequent application was declined. Cloudflare beacon configuration was corrected (#548). The owner accepted Search Console configuration. Follow-up work is recorded in the final owner decision.

## Accepted 1.0 limitations

- **Alerts in staging:** Public subscriber email delivery stays disabled until explicit owner approval; staging allowlist remains active.
- **Skate-only alert subscriptions:** By design (`sports/__init__.py` `delivery`), alert signup is enabled on Skate only; other sports display the header `Subscribe` control disabled until opted in post-1.0.
- **Email-footer POST unsubscribe response:** `GET /v1/unsubscribe?token=...` renders a mobile-friendly HTML confirmation form (preventing link-scanner auto-unsubscribes); submitting the form (`POST`) deletes all subscriber data and returns `200 {"status":"unsubscribed"}` JSON per the alerts API contract rather than a styled HTML thank-you page.
- **Newsletter inbox coverage:** `docs/promo-health.md` currently logs 46 of 64 subscribed stores with no newsletter mail in the last 14 days (store mailing cadence / pending confirmations); D-C3 hybrid AI extraction remains deferred post-1.0 unless evidence warrants it.
- **Hosted-runner CPU rotation:** GitHub `ubuntu-24.04` runners rotate between multiple CPU SKUs (`EPYC 9V45`, `EPYC 7763`, `Xeon 6975P-C`), so wall-clock timing comparisons and timing alerts apply only across matched-CPU runs while payload weight, DOM nodes, and JS heap are checked on every run.
- **Third-party retailer image CORS logs:** Some external retailer image CDNs (`tactics.com`, `universalcycles.com`, `christysports.com`, `salesforce.com`) emit third-party image CORS console errors inside catalog iframes without impacting rendering, functionality, or uncaught page errors (`0`).
- **Pre-#551 Skate saved data:** The 201 pre-#551 Skate rows lacking markdown evidence in `previous_data.json` are already dropped at build time (`0` published) and clear from saved data automatically on the next scheduled Skate scrape.
