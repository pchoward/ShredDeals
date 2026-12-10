"""Run one store's reader against the live site and print what it would list,
without saving anything (2026-12-05, Peter Glenn: check a new reader on real
pages before its PR is merged). Usage: python -m audit.try_store peterglenn ski
"""

import collections
import logging
import sys


SKATE_SIZES = {"skatewarehouse": ("Trucks", "Sneakers"), "exodus": ("Trucks", "Sneakers"), "kinetic": ("Sneakers",)}


def run(store, sport_id):
    import sports
    from sports import apparel
    sport = sports.SPORTS[sport_id]
    if store == "peterglenn":
        from sports import peterglenn
        scrapers = peterglenn.scrapers(sport_id) + peterglenn.apparel_scrapers(sport_id)
    elif sport_id == "skate" and store in SKATE_SIZES:
        # Wave C C-C3: check shoe and truck sizes on the live pages.
        import importlib
        scrapers = [scraper for scraper in importlib.import_module(f"stores.{store}").scrapers()
                    if scraper.part in SKATE_SIZES[store]]
    else:
        # Any store of the sport, by its name without spaces ("skiessentials",
        # "willisskiandboard"), e.g. to check new size readers (Wave C C-C3).
        key = lambda name: "".join(ch for ch in str(name).casefold() if ch.isalnum())
        scrapers = [scraper for scraper in sport.build_scrapers() if key(getattr(scraper, "name", "")) == store]
        if not scrapers:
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
                try:
                    off = 100 * (1 - float(item["price_new"]) / float(item["price_old"]))
                except (TypeError, ValueError, ZeroDivisionError):
                    off = 0.0  # no regular price yet; the listing rules decide later
                lines.append(f"    {item['name'][:70]} | ${item['price_new']} was ${item['price_old']} ({off:.0f}%)"
                             f" | {item.get('technical_specs') or {}}"
                             f"{' | shoe sizes ' + str(item['shoe_sizes']) if 'shoe_sizes' in item else ''}"
                             f"{' | truck sizes ' + str(item.get('truck_sizes')) if item.get('part') == 'Trucks' else ''}")
            for key in ("length", "mondo", "brake", "pole_length", "boot_size"):
                have = sum(1 for item in items if any((offer.get("specs") or {}).get(key)
                                                      for offer in item.get("technical_offers") or []))
                if have:
                    lines.append(f"    with {key}: {have} of {len(items)}")
            if items and items[0].get("part") in ("Sneakers", "Trucks"):
                key = "shoe_sizes" if items[0]["part"] == "Sneakers" else "truck_sizes"
                lines.append(f"    with sizes: {sum(1 for item in items if item.get(key))} of {len(items)}")
    return "\n".join(lines)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    print(run(sys.argv[1], sys.argv[2]))
