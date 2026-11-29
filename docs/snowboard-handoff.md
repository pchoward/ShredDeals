# Snowboard: handoff (2026-11-29)

PR #401 adds Snowboard as the fifth sport. This note is for whoever picks it up next (Codex or Claude).

## To get it live
1. Merge #401 once both PR checks are green.
2. Actions → **Scraper - Snowboard** → Run workflow. The first run reads up to 150 Tactics product pages, 2 s apart, so it takes longer than later runs.
3. Open shreddeals.com → Snowboard.

## Check after the first run (log: "Tactics <part>: N items ... product pages read")
- **No Tactics listings:** the tile markup changed. Compare `stores/tactics.py` `TacticsScraper.parse` with a probe sample:
  - Actions → Stores - Probe Candidates, `sample` = `https://www.tactics.com/limited-time-deals/snowboards`.
- **Boards without a Size or Width filter:** the product-page table read by `parse_product` in `sports/snowboard/tactics.py` differs from the fixture in `test_snowboard.py`.
  - Probe one product URL; its "Spec blocks" line shows the real markup.
  - Fix the parser and the fixture together.
- **No Profile, Shape or Flex:** the icon names differ. Add them to `ICON_KEYS` in `sports/snowboard/specs.py`.
- **Ski boots or skis showing up:** tighten `product_part` in `sports/snowboard/stores.py`, or `_SKI_GEAR` in `sports/rules.py`.
- **A snow shop reads nothing:** its sale collection names changed. Run the probe with its URL and update `SHOPS` in `sports/snowboard/stores.py`.

## Rules to keep
- Tactics' filtered pages (`/*/rp-`) are disallowed by its robots.txt. Never crawl them.
- Tactics returns 403 to cloud containers like Claude's. GitHub's runners can read it. Never work around the 403.
- Only marked-down items, at least 5% off and $2 (CLAUDE.md).
- Don't rename the `snow_*` / `snowboard_*` URL parameters once live.

## Next, when there's time
- **Codex task 32:** five tabs on a phone.
- **Codex task 31:** Skate apparel filters.
- **Snowboard apparel** (jackets, pants, bibs):
  1. Add a `snowboard-apparel` section in `sports/__init__.py`, like Ski's.
  2. Add a Snowboard entry to `GEAR_SHOPS` and `_OTHER_SPORTS` in `sports/apparel_stores.py` and `sports/apparel.py`. Snow clothing belongs on Ski and Snowboard.
  3. Add Apparel to Snowboard's headings.
- **Tactics boot and binding sizes:** not read yet. Find them on the product page's size picker.
