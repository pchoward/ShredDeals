# External catalog and Pages release review

Reviewed 2026-12-14 at [c627198](https://github.com/pchoward/ShredDeals/commit/c62719809fb25524352e85b17784279b5ce2f18d) after #517 and #518.

**Recommendation: keep the current inline publication path until the embedded catalog can finish or report a failed load.** The split path lost all filterable rows in the shell. The public site still serves inline data. No production settings or code were changed during testing.

## What runs today

The [Pages run](https://github.com/pchoward/ShredDeals/actions/runs/49280194869) and [CI run](https://github.com/pchoward/ShredDeals/actions/runs/49280194729) succeeded. All five live sport HTML responses matched the checked-in pages byte for byte. The live comparison covered HTML only. Browser experiments used local copies with off-site requests blocked.

[deploy-pages.yml](../.github/workflows/deploy-pages.yml) checks out current main, copies allowlisted files with [assemble_site.py](../ci/assemble_site.py), generates landing pages and the sitemap, then uploads and deploys a Pages artifact. The local assembly copied 57 files (73.6 MB) before landing generation. The resulting sitemap had 77 URLs. Re-running landing generation after splitting the same inputs produced identical landing files and sitemap.

Artifact deployment is working. Generating all sport pages from source data during deploy is still pending. The five sport HTML files, histories, homepage and navigation directory account for 35 tracked files (73.3 MB in this snapshot). Scrape workflows still commit generated files. The deploy workflow does not enable `SHRED_EXTERNAL_DATA`. Setting it only on the copy step would have no effect.

## Findings in rollout order

### 1. Blocker for the split rollout — embedded catalogs cache an empty row index

In Chromium at 1440 px, the [C-X2 journeys](../ci/check_sport_filters.cjs) passed **5/5 inline** and **0/5 split** on identical inventory. With a 900 ms delay on MTB technical JSON, the catalog had 6,596 items after initialization and zero indexed rows. The standalone catalog under the same delay indexed 6,596 and showed 1,170 tires. At 390 px the shell enabled search and dropped its loading state while technical JSON was still pending. This also reproduced on a separately rebuilt Ski preview.

The observed first call stack was `mountCategories → registerCategories → dealRows → indexDeals`.

- [skate-bridge.js](../previews/skate-bridge.js#L201) retries category registration on window load. Its [reveal fallback](../previews/skate-bridge.js#L283) assumes a complete document with a dealRows function is ready.
- [navigation.js](../previews/navigation.js#L1106) accepts that legacy API before the external fetches finish. Counting categories calls dealRows.
- [page.js](../page.js#L191) caches an empty array while the inline catalog marker is empty. It returns early on subsequent calls. [bootPage](../page.js#L9213) later installs the fetched data and calls init, but the earlier empty index survives.

**Antigravity follow-up.** Gate data-dependent bridge calls and shell reveal on the current document's explicit ready event for external catalogs. Keep the legacy fallback for actual legacy documents. Test My stuff and search registration before and after readiness.

An experimental guard in a disposable copy made mountCategories and reveal wait for shredCatalogReady when the catalog marker had data-src. All five desktop journeys then passed. Delayed 390 px runs showed 602 Skate decks, 1,170 MTB tires and 997 skis. This experiment is insufficient as a fix. With a simulated HTTP 503 for technical.json, the guarded shell stayed in its loading state even though the iframe had an error message. Surface an explicit failure to the parent, allow retry and preserve the selected URL. Ignore late signals from a departing document.

### 2. Deployment can accept an incomplete set of JSON files

[assemble_site.py](../ci/assemble_site.py#L33) requires the HTML pages. It copies optional siblings only when present. Removing `mtb/technical.json` in a temporary split tree still produced a successful assembly. The browser requires both referenced payloads to initialize.

**Claude follow-up.** Before upload, resolve each page's actual data-src references relative to that page. Require parseable files, matching generated versions where available, and valid catalog and technical records. Check lazy sections too. Continue accepting inline pages during migration. Build once from a single checkout and run the checks against the exact publish directory. Record the checked-out SHA because a workflow_run deployment reads current main. Retire committed output only after the generated artifact and rollback path have been verified.

### 3. Existing checks can miss the failure and overstate savings

- [check_external_data.cjs](../ci/check_external_data.cjs#L126) opens standalone Skate and MTB pages. Exercise the real shell on split data, including a delayed response, HTTP failure, retry and switching sport during loading. [audit_sports.cjs](../ci/audit_sports.cjs#L197) also reads inline technical JSON directly. Use the hydrated data in split mode.
- [build_preview.py](../ci/build_preview.py#L120) merges apparel for Skate only. The fresh preview had 5,361 MTB rows compared with 6,596 on the published page and 3,352 Ski rows compared with 5,409. Use the same input assembly for production and acceptance tests.
- [performance_metrics.py](../ci/performance_metrics.py#L47) measures the search index as catalog_json and omits required external catalog and technical bytes from initial_weight. Include those payloads once when referenced. Keep search, history and deferred sections separately identifiable. Version the metric definition before comparing across the transition.

## Measured size effect

Bytes per sport from the same input, gzip level 6. The last two columns compare inline sport HTML with the sum of independently compressed split HTML, catalog and technical JSON. They exclude the common shell, scripts, images, history and lazy sections. These are reproducible file measurements, not observed network transfer or time-to-interaction.

| Sport | Inline HTML | Split HTML | Inline gzip | Split initial gzip | Reduction |
|---|---:|---:|---:|---:|---:|
| Skate | 2,904,061 | 292,679 | 371,840 | 296,140 | 20.4% |
| Ski | 8,643,319 | 534,156 | 1,006,582 | 850,695 | 15.5% |
| Snowboard | 3,932,379 | 318,553 | 453,154 | 376,922 | 16.8% |
| MTB | 10,174,433 | 531,224 | 1,148,490 | 946,409 | 17.6% |
| BMX | 1,799,213 | 322,046 | 225,409 | 196,759 | 12.7% |

## Reproduction

Use the audited checkout and the repository's CI dependencies. Run from the repository root. The script creates disposable output outside the checkout. The final command reproduced the failure at the reviewed SHA.

```sh
python -m unittest test_page_split test_assemble_site test_landing_pages test_search_index test_shreddeals_publish
export AUDIT_DIR="$(mktemp -d)"
python ci/assemble_site.py "$AUDIT_DIR/inline"
python landing_pages.py "$AUDIT_DIR/inline"
python - <<'PY'
import os, shutil
from pathlib import Path
import page, sports
root = Path(os.environ["AUDIT_DIR"])
out = root / "split"
shutil.copytree(root / "inline", out)
for sport in sports.SPORTS.values():
    path = out / sport.page_path
    markup, files = page.split_page_data(path.read_text(encoding="utf-8"))
    path.write_text(markup, encoding="utf-8")
    for name, payload in files.items():
        path.with_name(name).write_text(payload, encoding="utf-8")
PY
node ci/check_sport_filters.cjs "$AUDIT_DIR/inline" "$AUDIT_DIR/inline-results"
node ci/check_sport_filters.cjs "$AUDIT_DIR/split" "$AUDIT_DIR/split-results"
```

The 42 Python tests passed. To isolate timing, serve the split tree locally and hold the response for `/mtb/technical.json` in Playwright. Compare `/?sport=mtb&type=tires` with `/mtb/sale_items_chart.html?type=tires`. Inspect the iframe's document.shredCatalogReady, catalog().order.length, dealRows().length and #statusCounts after release. Repeat with status 503. Re-run on the candidate deployment artifact before approving the switch.
