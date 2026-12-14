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
