"""Promo health report (Wave D, D-C4): ``docs/promo-health.md``.

Written by every promo check (``promo-check.yml``: ``python promos.py``), so a
missed sale shows up within a day instead of when a shopper notices:

* **Offers now:** what ``promos.json`` lists, per store.
* **Near misses:** store mail from the last NEAR_MISS_DAYS days, and flagship
  banners read in the browser (D-C2), that use sale wording ("sitewide",
  "use code", "extra 20%", "at checkout", "MEMBER30") but gave no offer.
  Each is either a sale the rules miss or a non-sale they rightly skip;
  either way someone should look.
* **Inbox:** each subscribed store's last mail, flagging stores silent for
  SILENT_DAYS or more.
* **Dropped mail:** sender domains the Worker refused (unknown sender, DMARC,
  too big), from its ``newsletter_drops`` counts (D-C1).
* **Browser read:** each flagship store's status.

Store text (subjects, domains) is untrusted: it's cut short, kept to
printable characters and escaped for Markdown; no mail body is copied in.
Only the matched sale word is shown for a near miss.
"""

import datetime
import os
import re

import promos

SILENT_DAYS = 14
NEAR_MISS_DAYS = 7
_NEAR_MISS = re.compile(
    r"\bsi[td]e[\s-]?wide\b|\bstore[\s-]?wide\b|\b(?:promo|discount|coupon)\s+code\b|\buse\s+code\b|"
    r"\bextra\s+\d{1,2}\s?%|\badditional\s+\d{1,2}\s?%|\bat\s+checkout\b|\bin\s+(?:the\s+)?cart\b|"
    r"\bMEMBER\d{1,2}\b|\bmembers?\s+(?:get|save)\s+\d{1,2}\s?%", re.I)


def _cell(text, limit=90):
    """Untrusted text for a Markdown table cell."""
    text = "".join(ch for ch in str(text or "") if ch.isprintable())
    text = " ".join(text.split())[:limit]
    return (text.replace("\\", "\\\\").replace("|", "\\|").replace("`", "'")
            .replace("<", "&lt;").replace(">", "&gt;").replace("[", "\\[").replace("]", "\\]")) or "—"


def _near_word(text):
    match = _NEAR_MISS.search(str(text or ""))
    return match.group(0).lower() if match else ""


def mail_near_misses(outcomes, today):
    """[(date, store, subject, word)] for recent mail with sale words and no offer."""
    misses = []
    oldest = today - datetime.timedelta(days=NEAR_MISS_DAYS)
    for outcome in outcomes or ():
        received = outcome.get("received")
        if outcome.get("welcome") or outcome.get("found") or not isinstance(received, datetime.date):
            continue
        if received < oldest:
            continue
        word = _near_word(outcome.get("subject")) or _near_word(outcome.get("text"))
        if word:
            misses.append((received, outcome.get("store") or "?", outcome.get("subject") or "", word))
    return sorted(misses, key=lambda miss: (miss[0], miss[1]), reverse=True)


def banner_near_misses(captures, today):
    """[(store, url, word)] for browser-read pages whose banners (not the
    page body) use sale words, where no offer was found on the page."""
    misses = []
    for store, entry in sorted((captures or {}).items()):
        for page in entry.get("pages") or ():
            html = str(page.get("html") or "")
            banners = html.split("<main>", 1)[0]
            word = _near_word(promos.page_text(banners))
            if not word:
                continue
            if promos.find(html, today) or promos.find_member(promos.page_text(html), today):
                continue
            misses.append((store, str(page.get("url") or ""), word))
    return misses


def store_banner_near_misses(store_diags, current):
    """[(store, url, word)] for plain-HTTP homepages whose top banner uses sale
    words where the store has no current offer listed."""
    active_stores = {p.get("store") for p in (current or ()) if p.get("source") != "email"}
    misses = []
    for store, diag in sorted((store_diags or {}).items()):
        if not isinstance(diag, dict) or diag.get("status") != "ok" or store in active_stores:
            continue
        word = _near_word(diag.get("banner"))
        if word:
            misses.append((store, str(diag.get("url") or ""), word))
    return misses


def store_read_issues(store_diags):
    """[(store, status, detail)] for plain-HTTP store reads that weren't ok."""
    issues = []
    for store, diag in sorted((store_diags or {}).items()):
        if not isinstance(diag, dict):
            continue
        status = diag.get("status")
        if status and status != "ok":
            issues.append((store, status, str(diag.get("detail") or "")))
    return issues


def inbox(mail, current, today):
    """[(store, last mail date or None, mails, offers now, silent)] for every
    subscribed store, silent ones first."""
    last, count = {}, {}
    for entry in mail or ():
        store = entry.get("store")
        try:
            received = datetime.datetime.fromtimestamp(int(entry.get("received_at")), datetime.timezone.utc).date()
        except (TypeError, ValueError, OverflowError, OSError):
            continue
        count[store] = count.get(store, 0) + 1
        if store not in last or received > last[store]:
            last[store] = received
    offers = {}
    for promo in current or ():
        if promo.get("source") == "email":
            offers[promo.get("store")] = offers.get(promo.get("store"), 0) + 1
    rows = []
    for store in promos.NEWSLETTER_STORES:
        seen = last.get(store)
        silent = seen is None or (today - seen).days >= SILENT_DAYS
        rows.append((store, seen, count.get(store, 0), offers.get(store, 0), silent))
    return sorted(rows, key=lambda row: (not row[4], row[0].lower()))


def report(today, current, stores, read, captures, mail, outcomes, drops, store_diags=None):
    """The report as Markdown."""
    issues = store_read_issues(store_diags)
    lines = [
        "# Promo health",
        "",
        f"Written by every promo check (`promo-check.yml`, `promo_health.py`). Last check: {today.isoformat()}.",
        "",
        "## Summary",
        "",
        f"- Offers listed: {len(current or [])} ({sum(1 for p in current or [] if p.get('source') == 'email')} from store mail).",
        f"- Store pages read: {len(read or ())} of {len(stores or {})}.",
    ]
    if issues:
        counts = {}
        for _, status, _ in issues:
            counts[status] = counts.get(status, 0) + 1
        parts = [f"{counts[k]} {k}" for k in ("blocked", "robots", "error") if counts.get(k)]
        lines.append(f"- Store page read issues: {', '.join(parts)} (distinguished from stores with no active promo).")
    if captures is None:
        lines.append("- Browser read: didn't run this check.")
    else:
        statuses = [entry.get("status") for entry in captures.values()]
        lines.append(f"- Browser read: {statuses.count('ok')} read, {statuses.count('blocked')} blocked, "
                     f"{statuses.count('error')} failed.")
    lines.append("- Store mail: " + ("not read this check." if mail is None else f"{len(mail)} mails from the last "
                                     f"{promos.NEWSLETTER_LOOKBACK} days."))

    lines += ["", "## Offers now", ""]
    if current:
        lines += ["| Store | Offer | Sports | Source | First seen |", "|---|---|---|---|---|"]
        for promo in current:
            lines.append(f"| {_cell(promo.get('store'))} | {_cell(promos.describe(promo), 140)} | "
                         f"{_cell(', '.join(promo.get('sports') or []))} | "
                         f"{'mail' if promo.get('source') == 'email' else 'store page'} | {_cell(promo.get('first_seen'))} |")
    else:
        lines.append("None.")

    lines += ["", f"## Near misses (last {NEAR_MISS_DAYS} days)", "",
              "Sale wording that gave no offer. Check whether it's a sale the rules miss; sign-up, "
              "markdown and shipping offers are skipped on purpose.", ""]
    mail_misses = mail_near_misses(outcomes, today)
    banner_misses = banner_near_misses(captures, today)
    seen_banners = {(s, u) for s, u, _ in banner_misses}
    store_misses = [m for m in store_banner_near_misses(store_diags, current) if (m[0], m[1]) not in seen_banners]
    if mail_misses or banner_misses or store_misses:
        lines += ["| Where | Store | What | Sale word |", "|---|---|---|---|"]
        for received, store, subject, word in mail_misses[:60]:
            lines.append(f"| Mail {received.isoformat()} | {_cell(store)} | {_cell(subject)} | {_cell(word, 30)} |")
        for store, url, word in banner_misses[:40]:
            lines.append(f"| Browser | {_cell(store)} | {_cell(url, 120)} | {_cell(word, 30)} |")
        for store, url, word in store_misses[:40]:
            lines.append(f"| Store page | {_cell(store)} | {_cell(url, 120)} | {_cell(word, 30)} |")
    else:
        lines.append("None.")

    if issues:
        lines += ["", "## Store page read issues", "",
                  "Stores that could not be read cleanly over plain HTTP (not counted as zero-promo).", "",
                  "| Store | Status | Detail |", "|---|---|---|"]
        for store, status, detail in issues:
            lines.append(f"| {_cell(store)} | {_cell(status, 20)} | {_cell(detail, 80)} |")

    lines += ["", "## Inbox", ""]
    if mail is None:
        lines.append("Store mail wasn't read this check.")
    else:
        silent = [row for row in inbox(mail, current, today) if row[4]]
        lines.append(f"{len(silent)} of {len(promos.NEWSLETTER_STORES)} subscribed stores sent nothing in "
                     f"{SILENT_DAYS} days.")
        lines += ["", "| Store | Last mail | Mails | Offers now | |", "|---|---|---|---|---|"]
        for store, seen, mails, offers, quiet in inbox(mail, current, today):
            lines.append(f"| {_cell(store)} | {seen.isoformat() if seen else 'never'} | {mails} | {offers} | "
                         f"{'silent' if quiet else ''} |")

    lines += ["", "## Dropped mail", ""]
    if drops is None:
        lines.append("Not read this check.")
    elif not drops:
        lines.append("None.")
    else:
        lines += ["| Sender domain | Reason | Count | Last | Last subject |", "|---|---|---|---|---|"]
        for drop in drops[:50]:
            try:
                when = datetime.datetime.fromtimestamp(int(drop.get("last_at")), datetime.timezone.utc).date().isoformat()
            except (TypeError, ValueError, OverflowError, OSError):
                when = "—"
            try:
                count = int(drop.get("count") or 0)
            except (TypeError, ValueError):
                count = 0
            lines.append(f"| {_cell(drop.get('domain'), 80)} | {_cell(drop.get('reason'), 30)} | {count} | {when} | "
                         f"{_cell(drop.get('subject'), 60)} |")

    lines += ["", "## Browser read", ""]
    if not captures:
        lines.append("Didn't run this check.")
    else:
        lines += ["| Store | Status | Pages |", "|---|---|---|"]
        for store, entry in sorted(captures.items()):
            lines.append(f"| {_cell(store)} | {entry.get('status')} | {len(entry.get('pages') or [])} |")
    return "\n".join(lines) + "\n"


def write(path, today, current, stores, read, captures, mail, outcomes, drops, store_diags=None):
    text = report(today, current, stores, read, captures, mail, outcomes, drops, store_diags=store_diags)
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return text
