"""Per-store, per-part scrape counts, and broken-store warnings.

Each run records how many items came back for every store/part key, and
whether the fetch failed. The file stays small: the last 30 runs, plus a
baseline of the last time each key actually had items.

For historical rows without completeness diagnostics, a warning fires when
both of the last two recorded runs for a key are bad.
An empty streak warns only when that category usually has items: not empty
on most recent runs, and not a low median. A failed fetch still warns.
One empty category does not warn. A later run that returns items clears the
warning. Keys that have never had items stay quiet.

A same-day re-run replaces that day's count. A baseline is dropped when the
saved run on its own date is empty or failed, including when a later day is
recorded. Otherwise a one-item scrape that was corrected to zero still looks
like the last good run.

Completeness checks additionally compare raw counts with the last 14 successful
observations per category. At least three prior dates are required; a drop must
be at least half the median, at least five items, and outside normal variability.
Repeated low counts remain suspect. A persistent pagination or feed failure
can return the same partial catalog each day, so repetition alone does not
establish a new baseline or make missing listings safe to retire.
New incomplete and failed scans warn immediately, and normal recovery clears
those warnings. Optional diagnostics and completeness_baseline fields extend historical files
without changing the existing count/failed or last-positive baseline fields.

A whole store is different. When every category comes back empty and that
store's baseline still has items, the run is suspect: each of those keys is
failed, previous listings are kept, and the report warns on that same run.
"""

import datetime
import json
import logging

logger = logging.getLogger("health")

HEALTH_PATH = "scrape_health.json"
MAX_RUNS = 30
# Successful observations are retained separately so repeated failures cannot
# roll the last healthy counts out of the baseline. Historical runs seed it.
COMPLETENESS_WINDOW = 14
COMPLETENESS_MIN_RUNS = 3
COMPLETENESS_MIN_DROP = 5
COMPLETENESS_DROP_FRACTION = 0.5
COMPLETENESS_MAD_MULTIPLIER = 3
ALERT_STREAK = 2
# Median item count below this is a normally small category. An empty streak
# there is not a drop. Failed fetches still warn.
MIN_TYPICAL_COUNT = 5
# Drops the owner confirmed are real (store/part key -> date confirmed). A
# key's baseline starts again on that date, so the new, lower count is listed
# instead of the guard holding the old listings (Store monitor, #326,
# 2026-11-26: Tactics' deck sale ended; Albe's has fewer frames on sale).
ACCEPTED_DROPS = {
    "Albe's BMX_Frames & Forks": "2026-11-26",
    # Owner, 2026-11-28: SkateWarehouse's completes sale really shrank (48 -> 19
    # on sale, 6 pass the filters); let the lower count through.
    "SkateWarehouse_Completes": "2026-11-28",
    # Owner, 2026-11-27: Tactics' Black Friday skate grids listed ~600
    # full-price items as 20% off (the code, not a markdown). They are no
    # longer read; the counts fall back, so the baselines restart cleanly.
    **{f"Tactics_{part}": "2026-11-28"
       for part in ("Decks", "Wheels", "Trucks", "Bearings", "Completes", "Protection")},
    # Owner, 2026-12-02: evo's Cyber Monday markdowns ended. Its sale feed was
    # read in full (4,239 products both days); in-stock markdowns fell from
    # 169 to 46, so the guard was holding ~145 ended Skate deals.
    **{f"evo_{part}": "2026-12-02" for part in ("Decks", "Wheels", "Trucks", "Accessories", "Protection")},
    # Store monitor, 2026-12-02: Black Friday sales ended. Sparky's Brands'
    # feed was read in full (346 products) with 0 markdowns left (136 the day
    # before); Mike's Bikes' markdowns fell from ~1,150 to 783.
    **{f"Sparky's Brands_{part}": "2026-12-03"
       for part in ("Bikes", "Frames & Forks", "Steering", "Drivetrain", "Wheels", "Wheel Parts", "Tires",
                    "Seating", "Braking", "Tools & Care", "Protection", "Packs")},
    "Mike's Bikes_Brakes": "2026-12-03",
    "Mike's Bikes_Drivetrain": "2026-12-03",
    # Store monitor, 2026-12-03: more Black Friday sales ended, each read in
    # full and steady over two or three runs. Source BMX US: 2,680 products,
    # markdowns 1,308 -> 331. Tactics trucks: 3 sale pages -> 1 (116 -> 7).
    **{f"Source BMX US_{part}": "2026-12-04"
       for part in ("Bikes", "Frames & Forks", "Steering", "Drivetrain", "Wheels", "Wheel Parts", "Tires",
                    "Seating", "Braking", "Tools & Care", "Protection", "Packs")},
    "Tactics_Trucks": "2026-12-04",
    "Tactics_Protection": "2027-01-01",  # again 2027-01-01: see below
    "evo_Poles": "2026-12-04",
    "Fanatik_Pedals": "2026-12-04",
    "Mike's Bikes_Tools & Care": "2026-12-04",
    "The Lost Co._Pedals": "2026-12-04",
    "The Lost Co._Wheels": "2026-12-04",
    # Store monitor, 2026-12-01: Sourceboards' Cyber Monday deck sale ended
    # (285 -> ~60, its usual count; 248 of the 285 were 15-24% off).
    "Sourceboards_Decks": "2026-12-01",
    # Store monitor, 2026-12-09: CCS's clearance wheels page is empty. It
    # loads normally (the same page template gave 10 clearance decks that
    # run) but shows no product links and no prices; the guard was holding
    # 4 OJ wheels from before.
    "CCS_Wheels": "2026-12-10",
    # Store monitor, 2027-01-01: three sales shrank for good and the guard held
    # the old listings for two weeks, each read being complete:
    # * (Tactics_Protection, above) its BMX protection sale ended again.
    # * SkateWarehouse's clearance trucks page loads and gives 7 trucks (12
    #   before filters) every run since 12-18, after 14 through 12-15.
    # * Tactics' BMX protection sale page shows 41 tiles, all at full price.
    # * Tactics' snowboard sale reads both pages and gives 3 boards (6 before
    #   filters), down from 12-14 before 12-20.
    "SkateWarehouse_Trucks": "2027-01-01",
    "Tactics_Snowboards": "2027-01-01",
    # The House was switched off on 2026-12-31 (its robots.txt disallows the
    # sale search pages; sports/ski/the_house.py). Its Ski listings end on
    # purpose, so the nightly "0 listings" volume alert is known.
    **{f"The House_{part}": "2027-01-01"
       for part in ("Skis", "Boots", "Bindings", "Poles", "Helmets", "Protection", "Packs")},
}
# A sale that ends is not a broken read (owner, 2026-12-04: "Yes" to letting
# the guard spot ended sales itself, after three nights of accepting Black
# Friday drops by hand). A Shopify store's whole sale feed is read each run
# (stores/shopify.py FEED_SUMMARIES); when it held its usual number of
# products, a category that shrank lost markdowns, not pages. Stores with no
# feed (HTML pages: Tactics, Zumiez) keep the old guard.
FEED_COMPLETE_FRACTION = 0.9
FEED_MIN_PRODUCTS = 20
FEED_WINDOW = 7
# The morning scrape is daily. A page older than a day and a half is stale.
STALE_AFTER_HOURS = 36


def empty_state():
    return {"runs": [], "baseline": {}}


def _good(result):
    return bool(result) and not result.get("failed") and not result.get("suspect") and int(result.get("count") or 0) > 0


def _bad(result):
    if not isinstance(result, dict):
        return True
    if result.get("failed") or result.get("suspect"):
        return True
    return int(result.get("count") or 0) <= 0


def _kind(older, newer):
    flags = [bool(older.get("failed")), bool(newer.get("failed"))]
    if all(flags):
        return "error"
    if not any(flags):
        return "empty"
    return "mixed"


def split_key(key):
    store, part = str(key).rsplit("_", 1)
    return store, part


def record_run(state, day, results, scanned_at=None, feeds=None):
    """Append or replace the run for ``day``. Update baselines on good keys.

    Replacing the same day means a manual re-run does not count as a second
    failure. ``scanned_at`` is the real scan timestamp when the caller has
    one. Raises TypeError when ``state`` is not usable; callers that must
    not stop the scrape catch that.
    """
    if not isinstance(state, dict):
        raise TypeError("health state must be a dict")
    raw_runs = state.get("runs") or []
    if not isinstance(raw_runs, list):
        raise TypeError("health runs must be a list")
    day = str(day)
    clean = {}
    for key, result in (results or {}).items():
        if not isinstance(result, dict):
            raise TypeError("each health result must be a dict")
        entry = {
            "count": int(result.get("count") or 0),
            "failed": bool(result.get("failed")),
        }
        if result.get("suspect"):
            entry["suspect"] = True
            entry["failed"] = True
        if isinstance(result.get("diagnostics"), dict):
            entry["diagnostics"] = dict(result["diagnostics"])
        clean[str(key)] = entry

    runs = []
    for run in raw_runs:
        if isinstance(run, dict) and run.get("date") != day:
            kept = {"date": run.get("date"), "results": run.get("results") or {}}
            if run.get("scanned_at"):
                kept["scanned_at"] = run.get("scanned_at")
            if isinstance(run.get("feeds"), dict):
                kept["feeds"] = run["feeds"]
            runs.append(kept)
    current = {"date": day, "results": clean}
    if scanned_at:
        current["scanned_at"] = str(scanned_at)
    sizes = feed_sizes(feeds)
    if sizes:
        current["feeds"] = sizes
    runs.append(current)
    runs.sort(key=lambda run: run.get("date") or "")
    runs = runs[-MAX_RUNS:]

    baseline = {}
    for key, info in (state.get("baseline") or {}).items():
        if isinstance(info, dict) and info.get("date") and int(info.get("count") or 0) > 0:
            baseline[str(key)] = {"date": str(info["date"]), "count": int(info["count"])}
    for key, result in clean.items():
        if _good(result):
            baseline[key] = {"date": day, "count": result["count"]}
    recorded = {}
    for run in runs:
        for key, result in (run.get("results") or {}).items():
            if isinstance(result, dict):
                recorded.setdefault(key, {})[str(run.get("date") or "")] = result
    for key, info in list(baseline.items()):
        # A same-day re-run can replace a count of 1 with 0 and leave the old
        # baseline behind. If that day's saved run is not good, drop it.
        result = (recorded.get(key) or {}).get(str((info or {}).get("date") or ""))
        if isinstance(result, dict) and not _good(result):
            baseline.pop(key, None)
    sample_state = {"runs": runs, "completeness_baseline": state.get("completeness_baseline") or {}}
    sample_keys = set(clean) | set(baseline)
    if isinstance(sample_state["completeness_baseline"], dict):
        sample_keys.update(sample_state["completeness_baseline"])
    for run in runs:
        sample_keys.update(run.get("results") or {})
    completeness = {}
    for key in sorted(sample_keys):
        samples = _successful_samples(sample_state, key)
        if samples:
            completeness[key] = samples
    return {"runs": runs, "baseline": baseline, "completeness_baseline": completeness}


def _observed_counts(series):
    counts = []
    for _day, result in series:
        if result.get("failed") or result.get("suspect"):
            continue
        counts.append(int(result.get("count") or 0))
    return counts


def _median(values):
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _successful_samples(state, key, before=None):
    """Merge additive saved samples with historical runs, one count per date.

    Runs take precedence, including a failed same-day replacement invalidating
    a saved success. Unknown/malformed observations are never baseline samples.
    """
    if not isinstance(state, dict):
        return []
    saved = state.get("completeness_baseline") or {}
    samples = saved.get(key, []) if isinstance(saved, dict) else []
    by_day = {}
    if isinstance(samples, list):
        for sample in samples:
            if not isinstance(sample, dict):
                continue
            try:
                day = datetime.date.fromisoformat(str(sample.get("date") or "")).isoformat()
                count = int(sample["count"])
            except (ValueError, TypeError, KeyError):
                continue
            if count >= 0:
                by_day[day] = count
    runs = state.get("runs") or []
    for run in runs if isinstance(runs, list) else []:
        if not isinstance(run, dict) or not isinstance(run.get("results"), dict):
            continue
        result = run["results"].get(key)
        if not isinstance(result, dict):
            continue
        try:
            day = datetime.date.fromisoformat(str(run.get("date") or "")).isoformat()
        except (ValueError, TypeError):
            continue
        by_day.pop(day, None)
        try:
            count = int(result["count"])
        except (ValueError, TypeError, KeyError):
            continue
        if count >= 0 and not result.get("failed") and not result.get("suspect"):
            by_day[day] = count
    accepted = ACCEPTED_DROPS.get(key, "")
    return [
        {"date": day, "count": by_day[day]}
        for day in sorted(by_day) if (before is None or day < str(before)) and day >= accepted
    ][-COMPLETENESS_WINDOW:]


def rolling_baseline(state, key, day):
    """Median and variability of successful scans strictly before this date."""
    samples = _successful_samples(state, key, before=day)
    counts = [sample["count"] for sample in samples]
    expected = _median(counts) if counts else None
    mad = _median([abs(count - expected) for count in counts]) if counts else None
    return {"expected_count": expected, "baseline_samples": len(counts),
            "median_absolute_deviation": mad}


def feed_sizes(feeds):
    """{store: products} from FEED_SUMMARIES-style {store: {"products": n}} or {store: n}."""
    sizes = {}
    for store, value in (feeds or {}).items():
        count = value.get("products") if isinstance(value, dict) else value
        try:
            count = int(count)
        except (TypeError, ValueError):
            continue
        if count >= 0:
            sizes[str(store)] = count
    return sizes


def feed_complete(state, store, feeds, day, previous_feeds=None):
    """Whether ``store``'s sale feed was read whole this run: about its usual
    number of products (median of recent runs, or the last run's summary
    when there is no history yet)."""
    current = feed_sizes(feeds).get(str(store))
    if current is None:
        return False
    prior = []
    for run in (state or {}).get("runs") or [] if isinstance(state, dict) else []:
        if not isinstance(run, dict) or str(run.get("date") or "") >= str(day):
            continue
        size = feed_sizes(run.get("feeds")).get(str(store))
        if size is not None:
            prior.append(size)
    prior = prior[-FEED_WINDOW:]
    if not prior:
        last = feed_sizes(previous_feeds).get(str(store))
        prior = [last] if last is not None else []
    if not prior:
        return False
    usual = _median(prior)
    return usual >= FEED_MIN_PRODUCTS and current >= usual * FEED_COMPLETE_FRACTION


# Catalog protection keeps a failed category's previous rows for at most this
# many calendar days in a row (deal integrity audit, 2026-12-16). In the 30
# runs before it, 217 of 236 failure streaks lasted 1-2 days; the longer ones
# were stores that had gone (SkatePro 8-9 days, Sparky's 14) or sales that had
# ended (Tactics Decks and SkateWarehouse Completes, 6 days of stale markdowns).
RETAIN_MAX_DAYS = 2


def failed_days_before(state, key, day):
    """Calendar days in a row, ending the day before ``day``, on which ``key``'s
    last recorded run failed. 0 when the day before was good or unrecorded."""
    if not isinstance(state, dict):
        return 0
    by_day = {}
    for run in state.get("runs") or []:
        if isinstance(run, dict) and isinstance(run.get("results"), dict) and str(run.get("date") or "") < str(day):
            result = run["results"].get(key)
            if isinstance(result, dict):
                by_day[str(run["date"])] = bool(result.get("failed"))
    try:
        cursor = datetime.date.fromisoformat(str(day)) - datetime.timedelta(days=1)
    except ValueError:
        return 0
    streak = 0
    while by_day.get(cursor.isoformat()):
        streak += 1
        cursor -= datetime.timedelta(days=1)
    return streak


def assess_run(current_data, failed_keys, health, day, suspect_keys=None, rule_excluded=None,
               feeds=None, previous_feeds=None, reads=None):
    """Assess raw results before retention or first-miss rows inflate counts.

    A drop must be at least 50%, at least five items, and exceed three median
    absolute deviations. Small/variable categories and insufficient histories
    are left alone. Suspect scans use the existing failed-key safety path.

    A drop is a sale that ended, not a short read, when the store's whole
    sale feed was read (Shopify, ``feeds``) or when the scraper read at least
    as many listings as the category usually keeps and fewer qualified
    (``reads``: {key: listings read}, HTML stores). On 2026-12-16 Tactics read
    380 deck tiles, none marked down any more, and the old guard kept 41
    stale decks because it only saw the 0 kept.
    """
    failed = set(failed_keys or [])
    whole_store = set(suspect_keys or [])
    results = {}
    for key in sorted(set(current_data or {}) | failed | whole_store):
        items = (current_data or {}).get(key)
        actual = len(items) if isinstance(items, list) else 0
        baseline = rolling_baseline(health, key, day)
        expected = baseline["expected_count"]
        explained = int((rule_excluded or {}).get(key) or 0)
        if expected is not None and explained:
            expected = max(0, expected - explained)
            baseline = dict(baseline, expected_count=expected, rule_excluded=explained)
        change = round(100 * (actual - expected) / expected, 1) if expected else None
        suspect = key in whole_store
        is_failed = key in failed or not isinstance(items, list)
        reason = "normal_variation"
        if is_failed:
            reason = "scrape_failed"
        elif suspect:
            reason = "whole_store_empty"
        elif baseline["baseline_samples"] < COMPLETENESS_MIN_RUNS:
            reason = "insufficient_history"
        elif expected is not None and expected >= MIN_TYPICAL_COUNT:
            drop = expected - actual
            suspect = (drop >= COMPLETENESS_MIN_DROP
                       and drop >= expected * COMPLETENESS_DROP_FRACTION
                       and drop > COMPLETENESS_MAD_MULTIPLIER * baseline["median_absolute_deviation"])
            if suspect:
                reason = "partial_catalog_drop" if actual else "empty_catalog_drop"
                try:
                    store_name = split_key(key)[0]
                except ValueError:
                    store_name = ""
                read = int((reads or {}).get(key) or 0)
                if store_name and feed_complete(health, store_name, feeds, day, previous_feeds):
                    suspect, reason = False, "sale_ended"
                    logger.info("%s: %s of about %s listed; its sale feed was read whole, so the sale shrank",
                                key, actual, expected)
                elif read >= expected:
                    suspect, reason = False, "sale_ended"
                    logger.info("%s: %s of about %s listed from %s listings read; the sale shrank",
                                key, actual, expected, read)
        diagnostics = dict(baseline, actual_count=actual, percentage_change=change, reason=reason)
        entry = {"count": 0 if is_failed or suspect else actual,
                 "failed": bool(is_failed or suspect), "diagnostics": diagnostics}
        if suspect:
            entry["suspect"] = True
        results[key] = entry
    return results


def _completeness_warning(key, day, result):
    diagnostics = result.get("diagnostics")
    if not isinstance(diagnostics, dict):
        return None
    reason = diagnostics.get("reason")
    if reason not in {"partial_catalog_drop", "empty_catalog_drop", "scrape_failed"}:
        return None
    try:
        store, part = split_key(key)
    except ValueError:
        return None
    return dict(diagnostics, key=key, store=store, part=part, dates=[day],
                kind="scan_failed" if reason == "scrape_failed" else "incomplete")


def normally_populated(series):
    """Whether the runs before a two-run streak usually had items.

    Empty on most of those runs, or a low median, is a normally quiet
    category. A later empty scrape is not a drop.
    """
    prior = list(series or [])[:-ALERT_STREAK]
    counts = _observed_counts(prior)
    if not counts:
        return False
    empties = sum(1 for count in counts if count <= 0)
    if empties * 2 > len(counts):
        return False
    return _median(counts) >= MIN_TYPICAL_COUNT


def _agreed_positive(series, baseline, key):
    """Last recorded good run, ignoring a baseline that disagrees with that day."""
    for day, result in reversed(series or []):
        if _good(result):
            return {"date": day, "count": int(result.get("count") or 0)}
    base = baseline.get(key) if isinstance(baseline, dict) else None
    if not isinstance(base, dict) or int(base.get("count") or 0) <= 0:
        return None
    day = str(base.get("date") or "")
    recorded = {run_day: result for run_day, result in series or []}
    if day in recorded and not _good(recorded[day]):
        return None
    return {"date": day, "count": int(base.get("count") or 0)}


def broken_store_warnings(state):
    """Immediate diagnosed failures/drops, plus legacy two-run warnings."""
    if not isinstance(state, dict):
        return []
    runs = [run for run in (state.get("runs") or []) if isinstance(run, dict) and run.get("date")]
    runs.sort(key=lambda run: run["date"])
    baseline = state.get("baseline") if isinstance(state.get("baseline"), dict) else {}
    keys = set(baseline)
    for run in runs:
        results = run.get("results") or {}
        if isinstance(results, dict):
            keys.update(results)
    warnings = []
    for key in sorted(keys):
        series = []
        for run in runs:
            results = run.get("results") or {}
            if isinstance(results, dict) and key in results and isinstance(results[key], dict):
                series.append((run["date"], results[key]))
        # A category no longer scraped (SkatePro Protection after 2026-11-25)
        # kept repeating its last failure in every admin email: only a key in
        # the latest run raises a warning, immediate or two-run.
        if not series or series[-1][0] != runs[-1]["date"]:
            continue
        if series:
            immediate = _completeness_warning(key, series[-1][0], series[-1][1])
            if immediate:
                warnings.append(immediate)
                continue
        if len(series) < ALERT_STREAK:
            continue
        (older_day, older), (newer_day, newer) = series[-2], series[-1]
        if not (_bad(older) and _bad(newer)):
            continue
        failed_streak = bool(older.get("failed") or newer.get("failed"))
        if not failed_streak and not normally_populated(series):
            continue
        base = _agreed_positive(series, baseline, key)
        if base and str(base.get("date") or "") >= older_day:
            base = None
        if not failed_streak and not base:
            continue
        if not base:
            base = {"date": "", "count": 0}
        try:
            store, part = split_key(key)
        except ValueError:
            continue
        warnings.append(
            {
                "key": key,
                "store": store,
                "part": part,
                "kind": _kind(older, newer),
                "dates": [older_day, newer_day],
                "last_positive_date": str(base.get("date")),
                "last_positive_count": int(base.get("count") or 0),
            }
        )
    return warnings


def warning_text(warning):
    """One sentence for the HTML report and the email."""
    store = warning.get("store") or "Unknown"
    part = warning.get("part") or "items"
    dates = " and ".join(warning.get("dates") or [])
    kind = warning.get("kind")
    if kind in {"incomplete", "scan_failed"}:
        actual = warning.get("actual_count", 0)
        expected = warning.get("expected_count")
        sentence = f"{store} {part}: "
        sentence += "scrape failed" if kind == "scan_failed" else "likely incomplete scrape"
        if dates:
            sentence += f" on {dates}"
        sentence += f"; received {actual} items"
        if expected is not None:
            sentence += f", expected about {expected:g}"
        change = warning.get("percentage_change")
        if change is not None:
            sentence += f" ({change:+g}%)"
        sentence += f". Reason: {warning.get('reason')}."
        sentence += " Previous listings were kept; missing-product tracking was skipped."
        sentence += " Check retailer availability, pagination, and fetch logs, then retry the category."
        return sentence
    if kind == "suspect":
        sentence = f"{store} returned no items in any category"
        if dates:
            sentence += f" on {dates[0]}"
        sentence += "."
        last = warning.get("last_positive_date")
        count = warning.get("last_positive_count")
        if last and count:
            sentence += f" Last good run on {last} had {count} items."
        sentence += " Previous listings were kept."
        sentence += " Check retailer availability, pagination, and fetch logs, then retry the affected categories."
        return sentence
    if kind == "error":
        problem = "failed to scrape"
    elif kind == "empty":
        problem = "came back with no items"
    else:
        problem = "failed to scrape or came back with no items"
    sentence = f"{store} {part} {problem} two runs in a row ({dates})."
    last = warning.get("last_positive_date")
    count = warning.get("last_positive_count")
    if last and count:
        noun = "item" if int(count) == 1 else "items"
        sentence += f" Last good run on {last} had {count} {noun}."
    return sentence


def baseline_conflicts(state):
    """Baselines whose own day was saved as empty or failed.

    A same-day re-run can replace a count of 1 with 0 and leave the old
    baseline behind. That leftover is not a last good run.
    """
    if not isinstance(state, dict):
        return []
    by_key = {}
    for run in state.get("runs") or []:
        if not isinstance(run, dict):
            continue
        day = str(run.get("date") or "")
        results = run.get("results") or {}
        if not isinstance(results, dict):
            continue
        for key, result in results.items():
            if isinstance(result, dict):
                by_key.setdefault(str(key), {})[day] = result
    conflicts = []
    for key, info in sorted((state.get("baseline") or {}).items()):
        if not isinstance(info, dict):
            continue
        day = str(info.get("date") or "")
        count = int(info.get("count") or 0)
        recorded = (by_key.get(str(key)) or {}).get(day)
        if count <= 0 or not isinstance(recorded, dict) or _good(recorded):
            continue
        try:
            store, part = split_key(key)
        except ValueError:
            continue
        conflicts.append(
            {
                "key": str(key),
                "store": store,
                "part": part,
                "date": day,
                "baseline_count": count,
                "recorded_count": int(recorded.get("count") or 0),
            }
        )
    return conflicts


def conflict_text(conflict):
    """One sentence for a baseline that disagrees with the saved run."""
    store = conflict.get("store") or "Unknown"
    part = conflict.get("part") or "items"
    saved = int(conflict.get("baseline_count") or 0)
    recorded = int(conflict.get("recorded_count") or 0)
    saved_noun = "item" if saved == 1 else "items"
    return (
        f"{store} {part} is saved as {saved} {saved_noun} on {conflict.get('date')}, "
        f"but that day's run recorded {recorded}. That saved count is not a last good run."
    )


TWO_RUN_BLURB = (
    "These categories usually have sale items. The last two runs came back empty or failed. "
    "A single empty run does not raise this warning."
)
SUSPECT_BLURB = (
    "A store that normally has sale items came back empty in every category. "
    "This run is marked suspect. Previous listings were kept, and the store card stays on the report."
)


def warnings_blurb(warnings, email=False):
    """Intro line above the warning list. Suspect stores do not wait for a second run."""
    kinds = set()
    for warning in warnings or []:
        if isinstance(warning, dict) and warning.get("kind"):
            kinds.add(warning["kind"])
    if kinds & {"incomplete", "scan_failed"}:
        return (
            "Some retailer categories failed or returned unusually low counts compared with successful scans. "
            "Those scans are not evidence of discontinued products; review the affected categories and retry."
        )
    if kinds and kinds <= {"suspect"}:
        return SUSPECT_BLURB
    text = TWO_RUN_BLURB
    if email:
        text = text.replace("raise this warning", "send this warning")
    if "suspect" in kinds:
        return f"{SUSPECT_BLURB} {text}"
    return text


def empty_store_keys(current_data, failed_keys, health, feeds=None, previous_feeds=None, day=None):
    """Keys to fail when a store that normally has items returned nothing.

    One empty category is left alone (bearings are often empty). Every
    category empty or failed, after a baseline with items, is a suspect store.
    """
    baseline = {}
    if isinstance(health, dict) and isinstance(health.get("baseline"), dict):
        baseline = health["baseline"]
    by_store = {}
    for key, items in (current_data or {}).items():
        store = str(key).rsplit("_", 1)[0]
        by_store.setdefault(store, []).append((str(key), items))
    failed = {str(key) for key in (failed_keys or [])}
    flagged = []
    for store, parts in by_store.items():
        got_items = False
        for key, items in parts:
            if key in failed or items is None:
                continue
            if isinstance(items, list) and items:
                got_items = True
                break
        if got_items:
            continue
        # A store whose every category is a confirmed drop really has nothing
        # on sale (Sparky's Brands after Black Friday, 2026-12-02).
        if all(key in ACCEPTED_DROPS for key, _ in parts):
            continue
        # Its whole sale feed was read and nothing in it is on sale now.
        if feeds and feed_complete(health, store, feeds, day or "9999-12-31", previous_feeds):
            continue
        normal = 0
        for bkey, info in baseline.items():
            if str(bkey).rsplit("_", 1)[0] != store or not isinstance(info, dict):
                continue
            normal += int(info.get("count") or 0)
        if normal <= 0:
            continue
        flagged.extend(key for key, _ in parts)
    return flagged


def suspect_store_warnings(suspect_keys, health, day=None):
    """One warning per store that came back empty across every category."""
    stores = []
    for key in suspect_keys or []:
        store = str(key).rsplit("_", 1)[0]
        if store not in stores:
            stores.append(store)
    baseline = {}
    if isinstance(health, dict) and isinstance(health.get("baseline"), dict):
        baseline = health["baseline"]
    warnings = []
    for store in stores:
        total = 0
        last = ""
        for bkey, info in baseline.items():
            if str(bkey).rsplit("_", 1)[0] != store or not isinstance(info, dict):
                continue
            total += int(info.get("count") or 0)
            date = str(info.get("date") or "")
            if date > last:
                last = date
        warnings.append(
            {
                "key": store,
                "store": store,
                "part": "all categories",
                "kind": "suspect",
                "dates": [str(day)] if day else [],
                "last_positive_date": last,
                "last_positive_count": total,
            }
        )
    return warnings


def results_from_run(current_data, failed_keys, suspect_keys=None):
    """Counts for health. A failed key is bad even if previous rows were kept."""
    failed = {str(key) for key in (failed_keys or [])}
    suspect = {str(key) for key in (suspect_keys or [])}
    failed |= suspect
    results = {}
    for key, items in (current_data or {}).items():
        key = str(key)
        is_failed = key in failed
        count = 0 if is_failed or not isinstance(items, list) else len(items)
        entry = {"count": count, "failed": is_failed}
        if key in suspect:
            entry["suspect"] = True
        results[key] = entry
    for key in failed:
        entry = {"count": 0, "failed": True}
        if key in suspect:
            entry["suspect"] = True
        results.setdefault(key, entry)
    return results


def _parse_moment(value):
    if isinstance(value, datetime.datetime):
        moment = value
    else:
        text = str(value or "").strip()
        if not text:
            return None
        try:
            moment = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            try:
                moment = datetime.datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    return moment


def failed_keys_on(state, day):
    """Store/part keys marked failed on ``day`` in ``scrape_health.json``."""
    day = str(day or "")[:10]
    if not day or not isinstance(state, dict):
        return []
    found = []
    for run in state.get("runs") or []:
        if not isinstance(run, dict) or str(run.get("date") or "")[:10] != day:
            continue
        results = run.get("results") or {}
        if not isinstance(results, dict):
            continue
        for key, result in results.items():
            if isinstance(result, dict) and result.get("failed") and str(key) not in found:
                found.append(str(key))
    return found


def scan_freshness(generated_at, now=None, failed_keys=None):
    """Whether the published scan is stale or recorded a failed store/part.

    Stale means the scan timestamp is more than ``STALE_AFTER_HOURS`` before
    ``now``. An unparseable timestamp is not called stale.
    """
    moment = _parse_moment(generated_at)
    if now is None:
        now = datetime.datetime.now(datetime.timezone.utc)
    elif not isinstance(now, datetime.datetime):
        now = _parse_moment(now) or datetime.datetime.now(datetime.timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    hours = None
    stale = False
    if moment is not None:
        hours = (now - moment).total_seconds() / 3600.0
        stale = hours > STALE_AFTER_HOURS
    failed = []
    for key in failed_keys or []:
        text = str(key)
        if text and text not in failed:
            failed.append(text)
    return {
        "stale": stale,
        "hours": None if hours is None else round(hours, 1),
        "failed": failed,
    }


def load_state(path=HEALTH_PATH):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return empty_state()
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Could not load scrape health (starting fresh): %s", exc)
        return empty_state()
    if not isinstance(data, dict):
        logger.error("Scrape health was not an object; starting fresh")
        return empty_state()
    return data


def state_json(state):
    return json.dumps(state or empty_state(), indent=2) + "\n"
