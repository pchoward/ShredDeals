# Performance drift monitor

The workflow is observation only. GitHub Actions emits nonblocking warning annotations for empirical performance regressions, incomplete browser observations, and any explicitly configured multi-filter budgets. No performance delta fails a build or sends email. Setup and build errors still fail the corresponding workflow step. Successful browser observations and incomplete trials appear together in the report. This uses the Store Drift Monitor pattern of a bounded JSON history, a latest report, and a Markdown job summary. Review the Performance drift observations workflow alongside the Store Drift and scrape health summaries.

## Regression notifications

Notifications derive from observed dispersion (median + 6×MAD) and catalog-normalized metrics rather than arbitrary millisecond budgets:

- **Payload weight (CPU-independent, every PR and scheduled run):** Flags `html.gzip_bytes` or `weight_per_product.gzip_bytes` when a run exceeds rolling history (`>= 3` samples, above `median + max(6×MAD, 5%)`) or rises `>= 10%` above the approved reference (above a small byte floor). Because `weight_per_product` normalizes by listing count, normal daily sale growth does not trigger false alarms.
- **Structural browser metrics (`dom_nodes`, `js_heap_bytes`, CPU-independent):** Compared across matching browser/OS/Playwright/schema runs regardless of hosted-runner CPU SKU, adjusted for catalog count growth, and flagged when excess growth exceeds `6×MAD` plus a practical floor (`+10%` DOM nodes, `+15%` JS heap).
- **Timing browser metrics (`ready_ms`, `filter_ms`, `sort_ms`, `search_ms`, `table_first_ms`, `multi_total_ms`, `multi_clear_all_ms`):** Evaluated strictly within matching runner CPU environments (so GitHub's EPYC 9V45 / EPYC 7763 / Xeon runner rotation never causes false alarms), requiring `> median + 6×MAD`, `>= 50 ms` absolute increase, and `>= 20%` over rolling matched-CPU history (`>= 3` samples) or `>= 25%` over a matched-CPU reference.

Regressions are recorded in `report.json` (`regressions`), summarized under `### Regression observations` in the Actions job summary, and emitted as nonblocking `::warning title=Performance regression::` annotations.

## What runs

Relevant pull requests build the same split site as Pages from saved data, measure the generated files without a browser, and compare payloads against `docs/performance-reference.json`. Changes to the browser harness also run a single browser trial per case on the PR to verify instrumentation. A scheduled or manually dispatched run also measures five serial trials per sport and viewport using the existing pinned Playwright and Chromium. Each trial gets an isolated browser context and uses the local server. External requests are blocked to remove retailer image and analytics variability. These results describe catalog and rendering cost in the reference environment. They do not measure CDN compression, image-transfer weight, or real-user performance.

Each sport records catalog HTML and its compact search index. The Top deals tab shares the shell and records its feed and display cap. Gzip sizes use the same compression level and deterministic timestamp. Initial bytes per product use the shell and the main payload for that view. The catalog JSON column is independent of that calculation for sport pages because the compact search index loads on demand.

Browser metrics include ready time, DOM nodes and JavaScript heap via CDP, and elapsed input-to-render time for filtering, sorting, search, switching sports, and opening/reopening the table. A double animation frame allows a paint after the observed change. Heap is Chromium-reported JavaScript heap, not total browser memory. Top deals has no sort or table scenario. Mobile does not show the layout switch, so the table opening uses a 1440 px viewport after the phone interactions and the selected preference is carried into phone cross-sport navigation. The report labels the table viewport in each trial. All catalog views verify Table and Cards after reload.

## Multi-filter measurements

Each MTB and Ski trial also runs the matching scenario from `ci/bench_filter_latency.cjs` in a fresh context at the same width. MTB selects 29-inch tubeless-ready tires and widths 2.4, 2.5 and 2.6. Ski selects 170–179 cm and two waist bands. Both end with Clear All. The benchmark clicks DOM controls directly, including those inside the closed mobile drawer. Timings measure filtering and rendering, excluding pointer movement and drawer gestures. Each step waits for the selected state, matching row count, mounted card IDs and two animation frames.

The report summarizes `multi_*` step times and `multi_total_ms` (median of per-trial sums). Raw samples include the initial and per-step listing counts in `multi_filter`. A failed step makes that trial incomplete. Earlier reports without these metrics contribute no observations to their baselines.

The optional repository variable `FILTER_BUDGETS_MS` accepts a JSON object mapping `sport.width.metric` to an approved millisecond limit. For example, the key for mobile Ski Clear All is `ski.390.multi_clear_all_ms`. Leave it unset until budgets are approved. Exceedances appear in `filter_budget_excesses`, the Actions summary and workflow warnings. No arbitrary thresholds ship enabled.

Search measures the global results page through the first visible result and two animation frames. The harness restores the prior view before testing table preferences and sport switches.

## Baselines and retention

Use the split delivery format for both current and reference builds. The workflow rejects inline builds and starts a separate rolling cache. The first accepted reference must have all 60 trials complete across 12 cases. Confirm the runner and browser versions match before interpreting deltas. The summary names changed environment fields when fixed browser deltas are unavailable, including CPU changes between hosted runners. Payload comparisons remain available. A failed reference run still uploads diagnostics. Do not promote it.

The owner approved [`ed7ba44`](https://github.com/pchoward/ShredDeals/commit/ed7ba4452cbd401c31abb15d8c82bad16264fffe) as the fixed split-catalog reference. [Run 49602943982](https://github.com/pchoward/ShredDeals/actions/runs/49602943982) completed five trials for each of the five sports and Top deals at both 390 and 1440 px. All 60 trials passed. The checked-in [report](performance-reference.json) is the unmodified root `report.json` from artifact `16909558317`.

Replacement requires owner approval. To measure a post-migration candidate, dispatch Performance drift observations with the full approved commit SHA in the reference input. The workflow checks out that SHA at depth one and measures it with the current harness. Verify the reported SHA, environment and sample completeness. To adopt the reference, commit the reviewed artifact's root report.json as docs/performance-reference.json. Subsequent runs read that file. Keep previous approved reports in Git history. A reference run does not replace rolling history.

The normal workflow uses the most recent 21 run records from a branch-scoped GitHub Actions cache. JSON reports, raw trials, summaries, and disk diagnostics are retained as workflow artifacts for 45 days. Caches are expendable. A cache miss restarts the rolling window and leaves fixed-reference comparisons available. The machine-readable report contains previous and recent window medians so a gradual rise can be inspected alongside sudden changes and fixed-reference deltas.

The report includes catalog counts, per-product sizes and compact catalog digests. The same-catalog comparison is the stricter browser comparison because it excludes observations with a different catalog digest. The all-catalog rolling and fixed deltas include potential catalog-growth effects. Where counts or digests differ, confirm the cause by building both revisions from equivalent saved catalogs before interpreting a rendering delta. Runner CPU, OS family, architecture, browser and harness versions partition browser comparisons. Review normal dispersion before proposing thresholds in a separate change.

## Reproduce and troubleshoot

From the checkout, use the existing Python requirements and pinned Playwright installation from the workflow:

    SHRED_EXTERNAL_DATA=1 python ci/build_site.py /tmp/sd-perf
    node ci/performance_browser.cjs /tmp/sd-perf /tmp/browser.json 5
    python ci/performance_metrics.py /tmp/sd-perf /tmp/performance --browser /tmp/browser.json --sha "$(git rev-parse HEAD)"

Start with the incomplete-trial messages and raw measurements when a metric is absent. Check the view's ready state and controls using the same catalog, viewport and runner setup. A catalog with no listings is a workload error. Each trial records a completion status. A failed or interrupted trial keeps its partial readings and failed stage for debugging. Only complete trials contribute to medians, and at least three of five trials are required. Retailer selection uses the alphabetically first visible retailer with results. Top deals excludes the alphabetically first sport shown in its results. Filter timings are compared only across runs with the same target; mixed-target trials do not produce a filter median. Card completion checks the result count and mounted card order, and table time ends at the first populated result row. The render wait includes two animation frames after the result check. Compare HTML and compact-index weight before attributing latency to rendering. Rebuild the approved reference on the new runner or Chromium only after validating comparability.

The workflow records free bytes and inodes, checkout and Git object sizes, generated preview size, and Python, npm and Chromium caches on a fresh runner. It uses shallow checkouts for both current and reference revisions. Local investigation can use df, du and git count-objects -vH without modifying the checkout. Preserve tracked catalogs and history when handling local disk pressure.
