# Deal integrity policy

Owner, 2026-12-16 (after 185 full-price Tactics wheels and trucks went live). Applies to every sport, every store and every scraper type. Claude owns it; Codex verifies it independently for the 1.0 acceptance audit (procedure below).

## The rule

A listing is published only when the store gives **evidence of a markdown**: a regular price above the current price, and the markdown clears the minimums (5% and $2 for everything; decks 10% for known brands and 15% for others; apparel 20%).

- No regular price: not a deal ("no markdown evidence"), whatever page it came from.
- Regular price equal to or below the current price: not a deal ("not marked down").
- Being on a sale, clearance or outlet page, or carrying a "SALE"/"CLEARANCE" label, is **not** evidence on its own. On 2026-12-16 Tactics' wheel and truck sale pages listed the whole range at full price, and SkateWarehouse's clearance trucks show no regular price at all.

Code: `filters.deal_evidence_reason(price_new, price_old)`. It runs in `filters.item_passes_filters` (the build, history, alerts, matching, Top deals inputs) and in `stores.base.Scraper._keep` (every HTML scraper). Shopify scrapers keep a variant only when `compare_at_price` is above `price`. `filters.filter_reason(name, part)` stays a scope check only, so price history is never pruned for a missing regular price.

## Accepted evidence

A scraper turns the store's own evidence into `price_old` and names it in the listing's `discount_source`:

| `discount_source` | Evidence | Used by |
| --- | --- | --- |
| `compare_at` | Shopify `compare_at_price` above `price` | All Shopify stores |
| `strike` | A struck-through or "was" price on the card | Tactics, Zumiez, SkateWarehouse, CCS clearance, SoCal, Peter Glenn, Christy, The House, Ski Essentials |
| `badge` | A store-stated "% off" badge, converted to a regular price | Tactics |
| `savings` | A stated "You save $X" | (none yet) |
| `msrp` | A stated MSRP line, where the owner approved it as the store's regular price | Universal Cycles (owner, 2026-11-29) |

Listings saved before 2026-12-16 have no `discount_source`; reports show them as `stated`. Tactics badges equal to a live checkout code's percent are still skipped (the badge is the code, `stores/tactics.py`). Checkout codes never change a listing's price; they go to the promo strip.

## Removing listings without evidence

- At scrape time the row is never kept. A saved row that fails the rule counts as a rule change, not a failed read (`pipeline.rule_excluded_counts`), so catalog protection doesn't hold on to it.
- Its price history stays. `history.record_misses` marks the history row `catalog scope: no markdown evidence`, so it never shows as Disappeared; the mark clears if the item comes back with a markdown.
- At build time `item_passes_filters` drops any such row, so a merge or a hand-run deploy cleans the live site without waiting for a scrape.

## Automated checks

| Check | Where | Effect |
| --- | --- | --- |
| Rule unit tests, every sport and part | `test_deal_integrity.py` | PR checks |
| Built page drops rows without evidence | `test_deal_integrity.py` | PR checks |
| Published site: every listing shows a regular price at least 5% above its price | `deal_integrity.py _site --check`, "Check deal integrity" step in `deploy-pages.yml` | Blocks the deploy; live site stays as it was |
| Evidence per sport and store in the scrape data | `deal_integrity.py --data`, same step | Deploy run summary |

## Verification procedure (for Codex's 1.0 audit)

1. `python -m unittest test_deal_integrity` passes.
2. Build and check the site: `python ci/build_site.py /tmp/site && python deal_integrity.py /tmp/site --check --data`. Expect "Every published listing shows a regular price at least 5% above its price" and exit 0.
3. In the latest "Pages - Deploy" run, the "Check deal integrity" step passed and its summary table shows `No evidence` = 0 for every store after the next scrape of that sport.
4. Spot-check at least 3 listings per HTML store against the store's product page (price and badge or strike price). Record mismatches in `docs/promo-health.md`. GitHub Actions can reach the stores; the Claude cloud sandbox can read pages through a web fetch only.
5. Confirm a store whose sale ended leaves the site within 2 days (catalog protection, `docs/architecture.md`).

## History

- 2026-12-16: deal integrity audit (Claude). 282 listings without proven markdowns: 197 full-price Tactics wheels, trucks and bearings, 81 stale Tactics rows kept by catalog protection after Tactics' sale ended, 4 SkateWarehouse clearance trucks with no regular price. BMX, Ski, MTB, Snowboard and Apparel had none. PR #550 dropped the Tactics tiles; this policy replaced its Tactics-only rule.
