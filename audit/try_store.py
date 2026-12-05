"""Run one store's reader against the live site and print what it would list,
without saving anything (2026-12-05, Peter Glenn: check a new reader on real
pages before its PR is merged). Usage: python -m audit.try_store peterglenn ski
"""

import collections
import logging
import sys


def run(store, sport_id):
    import sports
    from sports import apparel
    sport = sports.SPORTS[sport_id]
    if store == "peterglenn":
        from sports import peterglenn
        scrapers = peterglenn.scrapers(sport_id) + peterglenn.apparel_scrapers(sport_id)
    else:
        raise SystemExit(f"unknown store {store}")
    lines = []
    with sport.active():
        for scraper in scrapers:
            items = scraper.scrape()
            if items is None:
                lines.append(f"{scraper.part}: FAILED")
                continue
            brands = collections.Counter(item.get("brand") or "?" for item in items)
            lines.append(f"{scraper.part}: {len(items)} listings; brands {dict(brands.most_common(6))}")
            for item in items[:6]:
                off = 100 * (1 - float(item["price_new"]) / float(item["price_old"]))
                lines.append(f"    {item['name'][:70]} | ${item['price_new']} was ${item['price_old']} ({off:.0f}%)"
                             f" | {item.get('technical_specs') or {}}")
    return "\n".join(lines)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    print(run(sys.argv[1], sys.argv[2]))
