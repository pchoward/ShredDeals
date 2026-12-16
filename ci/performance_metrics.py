"""Build measurements and observation-only reporting for ShredDeals."""
import argparse
import gzip
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import platform
import re
import statistics

SPORTS = ("skate", "ski", "snowboard", "mtb", "bmx", "top")
KEEP_RUNS = 21
# Schema 2 (docs/catalog-deploy-review.md finding 3): the search index is
# reported as search_index (schema 1 called it catalog_json), and a page's
# deal data in catalog.json/technical.json counts toward initial_weight when
# the page names it. Runs of different schemas are never compared.
SCHEMA = 2
# Data files a page names (page.split_page_data): needed before the page can
# show deals, or fetched only when a section opens.
_DATA_SRC = re.compile(rb'<script type="application/json" id="([A-Za-z]+)" data-src="([^"?#]+)')
INITIAL_BLOCKS = {b"catalogJson", b"technicalCatalog"}


class ShellConfig(HTMLParser):
    def __init__(self):
        super().__init__()
        self.config = None
        self.reading = False

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "sportConfig":
            self.reading = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False

    def handle_data(self, data):
        if self.reading:
            self.config = json.loads(data)


def size(data):
    return {"raw_bytes": len(data), "gzip_bytes": len(gzip.compress(data, compresslevel=6, mtime=0))}


def page_data(site, page, html):
    """(initial, deferred) sizes of the data files ``html`` names, each file
    counted once. Inline pages name none and get zeros."""
    initial, deferred = {}, {}
    for block, name in _DATA_SRC.findall(html):
        path = (site / page).parent / name.decode("utf-8")
        (initial if block in INITIAL_BLOCKS else deferred).setdefault(path, size(path.read_bytes()))

    def total(found):
        return {key: sum(item[key] for item in found.values()) for key in ("raw_bytes", "gzip_bytes")}

    return total(initial), total(deferred)


def measure(site, sha, *, require_split=False):
    shell = (site / "index.html").read_bytes()
    config = ShellConfig()
    config.feed(shell.decode("utf-8"))
    cfg = config.config
    pages = {sport["id"]: sport.get("catalog") for sport in cfg["sports"]}
    report = {"schema": SCHEMA, "sha": sha, "mode": "observation", "shell": size(shell), "sports": {}}
    for sport in SPORTS:
        top = sport == "top"
        url = cfg["topDealsURL"] if top else cfg["searchIndexes"][sport]
        index = (site / url.split("?", 1)[0]).read_bytes()
        content = json.loads(index)
        count = len(content["deals"] if top else content["rows"])
        if not count:
            raise ValueError(f"{sport}: production catalog is empty")
        html = b"" if top else (site / pages[sport]).read_bytes()
        catalog_page = size(html)
        index_size = size(index)
        none = {"raw_bytes": 0, "gzip_bytes": 0}
        data, deferred = page_data(site, pages[sport], html) if not top else (none, none)
        if require_split and not top and not data["raw_bytes"]:
            raise ValueError(f"{sport}: expected external catalog data")
        total = {key: report["shell"][key] + catalog_page[key] + data[key] + (index_size[key] if top else 0)
                 for key in report["shell"]}
        report["sports"][sport] = {
            "products": count,
            "display_limit": content["shown"] if top else None,
            "catalog_digest": hashlib.sha256(index).hexdigest(),
            "search_index": index_size,
            "html": catalog_page,
            "page_data": data,
            "deferred_data": deferred,
            "initial_weight": total,
            "weight_per_product": {key: round(value / count, 2) for key, value in total.items()},
        }
    report["delivery"] = "split" if all(
        report["sports"][s]["page_data"]["raw_bytes"] for s in SPORTS[:-1]
    ) else "inline"
    return report


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def baseline(value, candidates):
    if not candidates:
        return None
    center = statistics.median(candidates)
    return {"median": center, "samples": len(candidates),
            "delta_pct": round((value - center) / center * 100, 1) if center else None,
            "mad": statistics.median(abs(item - center) for item in candidates)}


def same_build_mode(left, right):
    # Reports before the production switch measured the inline preview.
    return (left["schema"] == right["schema"] and
            left.get("delivery", "inline") == right.get("delivery", "inline"))


def size_comparisons(current, previous):
    """Compare payload growth with catalog count and normalized weight."""
    paths = (("products",), ("html", "raw_bytes"), ("html", "gzip_bytes"),
             ("search_index", "raw_bytes"), ("search_index", "gzip_bytes"),
             ("page_data", "raw_bytes"), ("page_data", "gzip_bytes"),
             ("initial_weight", "raw_bytes"), ("initial_weight", "gzip_bytes"),
             ("weight_per_product", "raw_bytes"), ("weight_per_product", "gzip_bytes"))

    def metric(run, sport, path):
        result = run["build"]["sports"].get(sport, {})
        for key in path:
            result = result.get(key, {}) if isinstance(result, dict) else {}
        return result if isinstance(result, (int, float)) else None

    rows = []
    for sport in current["build"]["sports"]:
        for path in paths:
            value = metric(current, sport, path)
            if value is None:
                continue

            def observations(runs):
                values = [metric(run, sport, path) for run in runs
                          if same_build_mode(run["build"], current["build"])]
                return baseline(value, [candidate for candidate in values if candidate is not None])

            rows.append({"sport": sport, "metric": ".".join(path), "value": value,
                         "rolling": observations(previous[-KEEP_RUNS:]),
                         "earlier_window": observations(previous[-KEEP_RUNS:-7]),
                         "recent_window": observations(previous[-7:]),
                         "reference": observations([current["reference"]]) if current["reference"] else None})
    return rows


STRUCTURAL_BROWSER_METRICS = frozenset({"dom_nodes", "js_heap_bytes"})
TIMING_REGRESSION_METRICS = frozenset({
    "ready_ms", "filter_ms", "sort_ms", "search_ms",
    "table_first_ms", "multi_total_ms", "multi_clear_all_ms",
})
PAYLOAD_REGRESSION_METRICS = ("html.gzip_bytes", "weight_per_product.gzip_bytes")
MAD_SIGMA = 6.0
MIN_ROLLING_SAMPLES = 3


def _environment_matches(left, right, *, ignore_cpu=False):
    if not ignore_cpu:
        return left == right
    return ({k: v for k, v in left.items() if k != "cpu"} ==
            {k: v for k, v in right.items() if k != "cpu"})


def compare(current, previous):
    """Group browser medians only across like environments and workloads.

    Timing metrics require an identical runner environment (including CPU) so
    hosted-runner hardware changes never create false timing deltas. Structural
    metrics (``dom_nodes``, ``js_heap_bytes``) ignore CPU while still requiring
    the same browser, Playwright, OS, arch, and schema.
    """
    def compatible(run, case, ignore_cpu=False):
        if not same_build_mode(run["build"], current["build"]):
            return None
        prior_env = (run["browser"] or {}).get("environment")
        if prior_env is None or not _environment_matches(prior_env, current["browser"]["environment"],
                                                         ignore_cpu=ignore_cpu):
            return None
        return next((entry for entry in run["browser"]["cases"]
                     if (entry["sport"], entry["width"]) == (case["sport"], case["width"])), None)

    rows = []
    for case in (current["browser"] or {}).get("cases", []):
        sport = case["sport"]
        for metric, value in case["metrics"].items():
            ignore_cpu = metric in STRUCTURAL_BROWSER_METRICS

            def observations(runs):
                candidates = []
                for run in runs:
                    earlier = compatible(run, case, ignore_cpu=ignore_cpu)
                    if not earlier or metric not in earlier["metrics"]:
                        continue
                    if metric == "filter_ms" and earlier.get("filter_target") != case.get("filter_target"):
                        continue
                    candidates.append(earlier["metrics"][metric])
                return baseline(value, candidates)

            prior = [run for run in previous if run["id"] != current["id"]]
            matched = [run for run in prior if
                       run["build"]["sports"][sport]["catalog_digest"] ==
                       current["build"]["sports"][sport]["catalog_digest"]]
            rows.append({"sport": sport, "width": case["width"], "metric": metric, "value": value,
                         "rolling": observations(prior[-KEEP_RUNS:]),
                         "earlier_window": observations(prior[-KEEP_RUNS:-7]),
                         "recent_window": observations(prior[-7:]),
                         "same_catalog": observations(matched[-KEEP_RUNS:]),
                         "reference": observations([current["reference"]]) if current["reference"] else None})
    return rows


def filter_budget_excesses(rows, budgets):
    """Only compare measured medians to explicitly approved per-viewport budgets."""
    excesses = []
    for row in rows:
        if not row["metric"].startswith("multi_"):
            continue
        key = f'{row["sport"]}.{row["width"]}.{row["metric"]}'
        limit = budgets.get(key)
        if limit is not None and row["value"] > limit:
            excesses.append({"key": key, "median_ms": row["value"], "budget_ms": limit})
    return excesses


def _trial_mad(run, sport, width, metric):
    if not run or not run.get("browser"):
        return 0.0
    case = next((entry for entry in run["browser"].get("cases", [])
                 if (entry["sport"], entry["width"]) == (sport, width)), None)
    if not case:
        return 0.0
    return float(((case.get("dispersion") or {}).get(metric) or {}).get("mad") or 0.0)


def detect_regressions(current, rows, sizes):
    """Flag empirical regressions from observed dispersion without arbitrary ms budgets.

    - Payload efficiency (``html.gzip_bytes``, ``weight_per_product.gzip_bytes``)
      is deterministic and CPU-independent, checked against rolling history
      (>=3 runs, > median + max(6*MAD, 5%)) and the approved reference (>=10%
      above a minimum byte floor).
    - Structural browser metrics (``dom_nodes``, ``js_heap_bytes``) are
      CPU-independent and normalized against catalog product-count growth so
      larger daily sales do not trigger false alarms.
    - Timing browser metrics are evaluated only against matched-CPU runs
      (same-catalog or rolling history with >=3 samples, or matched-CPU
      reference with recorded dispersion) and must exceed both 6*MAD and a
      practical relative + 50 ms floor.
    """
    regressions = []
    product_deltas = {}
    for row in sizes:
        if row["metric"] == "products":
            product_deltas[row["sport"]] = {
                source: (row[source]["delta_pct"] if row[source] and row[source]["delta_pct"] is not None else 0.0)
                for source in ("rolling", "reference")
            }

    for row in sizes:
        metric = row["metric"]
        if metric not in PAYLOAD_REGRESSION_METRICS:
            continue
        sport, value = row["sport"], row["value"]
        min_bytes = 1024.0 if metric == "html.gzip_bytes" else 5.0
        rolling = row["rolling"]
        reference = row["reference"]
        picked = None
        if rolling and rolling["samples"] >= MIN_ROLLING_SAMPLES:
            med, mad, delta = rolling["median"], rolling["mad"], rolling["delta_pct"]
            band = max(MAD_SIGMA * mad, 0.05 * med, min_bytes)
            if value > med + band:
                picked = ("rolling", rolling, mad)
        if not picked and reference and reference["median"]:
            med, delta = reference["median"], reference["delta_pct"]
            if delta is not None and delta >= 10.0 and (value - med) >= min_bytes:
                picked = ("reference", reference, 0.0)
        if picked:
            source, stats, spread = picked
            regressions.append({
                "kind": "payload",
                "sport": sport,
                "width": None,
                "metric": metric,
                "baseline": source,
                "value": value,
                "median": stats["median"],
                "mad": round(spread, 2),
                "delta_pct": stats["delta_pct"],
                "samples": stats["samples"],
            })

    for row in rows:
        sport, width, metric, value = row["sport"], row["width"], row["metric"], row["value"]
        cur_mad = _trial_mad(current, sport, width, metric)
        ref_mad = _trial_mad(current.get("reference"), sport, width, metric)

        if metric in STRUCTURAL_BROWSER_METRICS:
            rel_floor = 10.0 if metric == "dom_nodes" else 15.0
            candidates = []
            if row["same_catalog"] and row["same_catalog"]["samples"] >= MIN_ROLLING_SAMPLES:
                candidates.append(("same_catalog", row["same_catalog"], max(row["same_catalog"]["mad"], cur_mad), 0.0))
            elif row["rolling"] and row["rolling"]["samples"] >= MIN_ROLLING_SAMPLES:
                growth = max(0.0, product_deltas.get(sport, {}).get("rolling", 0.0))
                candidates.append(("rolling", row["rolling"], max(row["rolling"]["mad"], cur_mad), growth))
            if row["reference"] and row["reference"]["median"]:
                growth = max(0.0, product_deltas.get(sport, {}).get("reference", 0.0))
                candidates.append(("reference", row["reference"], max(ref_mad, cur_mad), growth))
            for source, stats, spread, growth in candidates:
                delta = stats["delta_pct"]
                if delta is None:
                    continue
                excess_pct = delta - growth
                if excess_pct >= rel_floor and value > stats["median"] + MAD_SIGMA * spread:
                    regressions.append({
                        "kind": "structural",
                        "sport": sport,
                        "width": width,
                        "metric": metric,
                        "baseline": source,
                        "value": round(value, 2),
                        "median": round(stats["median"], 2),
                        "mad": round(spread, 2),
                        "delta_pct": delta,
                        "excess_over_catalog_pct": round(excess_pct, 1),
                        "samples": stats["samples"],
                    })
                    break
        elif metric in TIMING_REGRESSION_METRICS:
            candidates = []
            if row["same_catalog"] and row["same_catalog"]["samples"] >= MIN_ROLLING_SAMPLES:
                candidates.append(("same_catalog", row["same_catalog"], max(row["same_catalog"]["mad"], cur_mad), 20.0))
            elif row["rolling"] and row["rolling"]["samples"] >= MIN_ROLLING_SAMPLES:
                candidates.append(("rolling", row["rolling"], max(row["rolling"]["mad"], cur_mad), 20.0))
            elif row["reference"] and row["reference"]["median"]:
                candidates.append(("reference", row["reference"], max(ref_mad, cur_mad), 25.0))
            for source, stats, spread, rel_floor in candidates:
                delta = stats["delta_pct"]
                if delta is None:
                    continue
                if delta >= rel_floor and (value - stats["median"]) >= 50.0 and value > stats["median"] + MAD_SIGMA * spread:
                    regressions.append({
                        "kind": "timing",
                        "sport": sport,
                        "width": width,
                        "metric": metric,
                        "baseline": source,
                        "value": round(value, 2),
                        "median": round(stats["median"], 2),
                        "mad": round(spread, 2),
                        "delta_pct": delta,
                        "samples": stats["samples"],
                    })
                    break

    return regressions


def _format_regression(entry):
    scope = f'{entry["sport"]}/{entry["width"]}px' if entry["width"] is not None else entry["sport"]
    extra = f' (catalog-adjusted +{entry["excess_over_catalog_pct"]}%)' if "excess_over_catalog_pct" in entry else ""
    return (f'{scope} {entry["metric"]} measured {entry["value"]} vs {entry["baseline"]} median '
            f'{entry["median"]} ({entry["delta_pct"]:+g}%, MAD {entry["mad"]}){extra}')


def summarize(output, build, browser, history, reference, run_id, budgets=None):
    if reference and not same_build_mode(reference["build"], build):
        raise ValueError("Reference schema or catalog delivery differs from the measured site")
    current = {"id": run_id, "build": build, "browser": browser, "reference": reference}
    rows = compare(current, history)
    previous = [run for run in history if run["id"] != run_id]
    sizes = size_comparisons(current, previous)
    previous.append({**current, "reference": None})
    dump(output / "history.json", {"runs": previous[-KEEP_RUNS:]})
    excesses = filter_budget_excesses(rows, budgets or {})
    regressions = detect_regressions(current, rows, sizes)
    dump(output / "report.json", {**current, "comparisons": rows, "size_comparisons": sizes,
                                  "filter_budget_excesses": excesses, "regressions": regressions})
    reference_note = ""
    if browser and reference:
        prior_browser = reference.get("browser") or {}
        prior_env = prior_browser.get("environment", {})
        if prior_env != browser["environment"]:
            changed = sorted(key for key in prior_env.keys() | browser["environment"].keys()
                             if prior_env.get(key) != browser["environment"].get(key))
            if changed == ["cpu"]:
                reference_note = ("Fixed browser timing comparisons skipped because the environment changed "
                                  "(cpu). Payload and structural browser comparisons remain available.")
            else:
                reference_note = ("Fixed browser comparisons skipped because the environment changed "
                                  f"({', '.join(changed)}). Payload comparisons remain available.")
    if os.getenv("GITHUB_ACTIONS") == "true":
        if reference_note:
            print(f"::notice title=Performance reference::{reference_note}")
        for entry in regressions:
            print(f"::warning title=Performance regression::{_format_regression(entry)} at {build['sha']}")
        for entry in excesses:
            print(f"::warning title=Filter performance budget::{entry['key']} "
                  f"measured {entry['median_ms']:.1f} ms against {entry['budget_ms']} ms at {build['sha']}")
        if browser and browser["errors"]:
            print(f"::warning title=Incomplete performance observations::{len(browser['errors'])} "
                  "trial(s) incomplete. See the job summary for stages and reproduction steps.")

    def percent(stats):
        return "—" if stats is None or stats["delta_pct"] is None else f'{stats["delta_pct"]:+g}%'
    lines = ["## Performance drift · observation only", "",
             f'Commit `{build["sha"]}` · run `{run_id}`',
             f'Fixed reference: {reference["build"]["sha"] if reference else "awaiting approval"}', "",
             "| Sport | Products | HTML bytes | HTML gzip bytes | Page data bytes | Initial gzip bytes | "
             "Search index bytes | Initial bytes/product |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for sport, data in build["sports"].items():
        lines.append(f'| {sport} | {data["products"]} | {data["html"]["raw_bytes"]} | '
                     f'{data["html"]["gzip_bytes"]} | {data["page_data"]["raw_bytes"]} | '
                     f'{data["initial_weight"]["gzip_bytes"]} | {data["search_index"]["raw_bytes"]} | '
                     f'{data["weight_per_product"]["raw_bytes"]} |')
    lines.extend(["", "Initial weight is the shell, the sport page and the deal data it names (catalog.json, "
                  "technical.json), each once. Top deals uses the shell and its feed. The search index and the "
                  "lazy sections (deferred data) are reported separately.", "",
                  "Reproduce with `SHRED_EXTERNAL_DATA=1 python ci/build_site.py /tmp/sd-perf` and "
                  "`node ci/performance_browser.cjs /tmp/sd-perf /tmp/browser.json 5`.", ""])
    if regressions:
        lines.extend(["### Regression observations", ""])
        for entry in regressions:
            lines.append(f'- {_format_regression(entry)}.')
        lines.append("")
    elif reference or len(previous) > MIN_ROLLING_SAMPLES:
        lines.extend(["### Regression observations", "", "No performance regressions observed.", ""])
    deltas = [row for row in sizes if row["rolling"] or row["reference"]]
    if deltas:
        lines.extend(["", "| Sport | Size metric | Current | Rolling Δ | Fixed Δ |",
                      "|---|---|---:|---:|---:|"])
        for row in deltas:
            lines.append(f'| {row["sport"]} | {row["metric"]} | {row["value"]} | '
                         f'{percent(row["rolling"])} | {percent(row["reference"])} |')
    if browser:
        if reference_note:
            lines.extend([reference_note, ""])
        lines.extend(["| Sport | Width | Complete trials | Filter target |",
                      "|---|---:|---:|---|"])
        for case in browser["cases"]:
            lines.append(f'| {case["sport"]} | {case["width"]} | '
                         f'{case["completed_trials"]}/{case["attempted_trials"]} | '
                         f'{case["filter_target"] or "—"} |')
        lines.extend(["", "Incomplete trials are excluded from all browser medians.", ""])
        lines.extend([f'Environment: `{json.dumps(browser["environment"], sort_keys=True)}`', "",
                      "| Sport | Width | Metric | Median | Rolling Δ | Same catalog Δ | Fixed Δ |",
                      "|---|---:|---|---:|---:|---:|---:|"])
        for row in rows:
            lines.append(f'| {row["sport"]} | {row["width"]} | {row["metric"]} | {row["value"]:.2f} | '
                         f'{percent(row["rolling"])} | {percent(row["same_catalog"])} | {percent(row["reference"])} |')
        if excesses:
            lines.extend(["", "### Multi-filter medians above configured budgets", ""])
            for entry in excesses:
                lines.append(f'- {entry["key"]} measured {entry["median_ms"]:.1f} ms '
                             f'against {entry["budget_ms"]} ms.')
        for error in browser["errors"]:
            lines.append(f'- Incomplete measurement for {error["sport"]}/{error["width"]}, trial '
                         f'{error["trial"]} ({error.get("stage", "unknown stage")}): {error["message"]}')
    report = "\n".join(lines) + "\n"
    (output / "summary.md").write_text(report)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as handle:
            handle.write(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sha", default=os.getenv("GITHUB_SHA", "local"))
    parser.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID", platform.node()))
    parser.add_argument("--require-split", action="store_true")
    parser.add_argument("--browser", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    build = measure(args.site, args.sha, require_split=args.require_split)
    read = lambda path: json.loads(path.read_text()) if path and path.is_file() else None
    summarize(args.output, build, read(args.browser), (read(args.history) or {}).get("runs", []),
              read(args.reference), args.run_id, json.loads(os.getenv("FILTER_BUDGETS_MS") or "{}"))


if __name__ == "__main__":
    main()
