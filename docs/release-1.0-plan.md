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
- **Codex:** Independent verification, architecture review, regression protection and release acceptance testing.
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

## Progress log

Updated 2026-12-14 (Claude, Codex, Antigravity).

- **§1 Wave C:** C-A1 to C-A8 and C-C1 to C-C3 are merged (#468–#470, #472, #478, #479, #483, #485, #489, #493). C-C4 is merged: part 1 (MTB title specs, MTB filter order, #521) and part 2 (BMX title specs, a Race filter, BMX and Snowboard filter order, #523; #522 landed on #521's branch, so #523 carried it to main). BMX store gaps (tire width at Albe's and Source, crank length, driver) remain where titles and variants don't state them. Coverage baselines are not yet recorded.
- **§2 Wave D:** spec, D-A1, D-A2, D-C1, D-C2, D-C4 and D-X1 are merged (#506–#514, #516). Live browser verification on `https://shreddeals.com` (`1280 px` & `390 px`) confirmed all 7 Top deals promos, sport promo strips, and zero JS runtime errors / zero overflow. D-C3 (AI extraction) is held for the owner. The browser capture (#513) has not yet been checked on live stores.
- **§3 Architecture:** track 8 step 2 is merged (#520); deploy builds every page from saved data and scrapes commit data only. `assemble_site` now refuses missing or broken data files (finding 2 in `catalog-deploy-review.md`). Track 4 (#517) and the shell-readiness, HTTP `503` retry UI, and hydrated `audit_sports.cjs` fix (#525, finding 1 & frontend test items of finding 3) are merged and independently verified by Codex (`8/8` scenarios). Claude's catalog fixes for the rest of findings 2 and 3 are in review (#527): the deploy also refuses malformed records, data from another build and filters for listings the catalog lacks, and names the commit it built; the PR preview builds pages exactly as the deploy does; `performance_metrics.py` moves to schema 2 and counts catalog.json and technical.json in initial weight. `SHRED_EXTERNAL_DATA=1` stays off in `deploy-pages.yml` until #527 merges and Codex verifies it.
- **§4 Operations and §5 Commercial:** not started in this log. Alert delivery is still off. AvantLink, Search Console and analytics checks are the owner's.

