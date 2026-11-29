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

## First run (2026-11-29)
- **Listings:** 655 from 7 stores. Tactics has 25 boards; its Limited Time Deals page currently shows the same boards as its sale page.
- **Boards:** sizes filled for 165 of 177.
- **Profiles:** Tactics' combined profiles ("Directional Camber with Rocker") now read as Hybrid Camber or Hybrid Rocker.
- **Utah Ski profiles:** its tags call some hybrid boards "Rocker" (T.Rice Pro, Capita Paradise). To check: read the tag wording from a Shopify `products.json` sample and use only a "Profile:"-style tag if that's how it's written.

## Next, when there's time
- **Codex task 32:** five tabs on a phone.
- **Codex task 31:** Skate apparel filters.
- **Snowboard apparel:** done in #401. It runs in "Scraper - Apparel".
  - **Stores:** Tactics' snowboard clothing deals, with types and gender from names and no product pages; the snow shops' general sale sections.
  - **Missing sizes:** Tactics apparel has no sizes yet.
- **Tactics boot and binding sizes:** not read yet. Find them on the product page's size picker.
