# Dirt Jump (ShredDeals 1.1)

Owner brief 2026-12-24: Dirt Jump gear is **MTB first and cross-listed in
BMX**. It is a filter, not a sixth sport and not a category of its own.
Rules: `sports/dirt_jump.py`. Tests: `test_dirt_jump.py`.

## How it works

| Page | Filter | Link |
|---|---|---|
| MTB | Riding type: Dirt jump (existing filter) | `/?sport=mtb&mtb_ride=dirt+jump` |
| BMX | Discipline: Dirt Jump (existing filter, new value) | `/?sport=bmx&bmx_discipline=Dirt+Jump` |

- Menu: a Dirt Jump entry after All products on both sports.
- Global search shows an offer listed under several sports once, with a tag
  per sport, MTB first (`dup` in `navigation/search-*.json`, written by
  `search_index._mark_shared`; `ShredGlobalFilters.uniqueOffers`). This covers
  every sport, not only dirt jump. Same link, store and price only.
- Crawlable pages: `/mtb/dirt-jump/` and `/bmx/dirt-jump/` (`landing_pages.py`).
- A listing is stored once, by the sport that scraped it. The build adds it to
  the other page with the same URL and price history
  (`sports/dirt_jump_merge.py`). Nothing extra is stored.
- Forks, wheels, tires and so on stay under their usual headings.

## What counts

One of these, never wheel size or compatibility alone:

1. The title says dirt jump, slopestyle or DJ.
2. The store files it there (product type or tags).
3. It is a model line the maker sells for dirt jumping (`MODELS`).

Kids' bikes, cruisers, spare parts and 20" BMX tires don't count, whatever
the title says. Three model names need more evidence because they cover other
products: Maxxis DTH (only a stated 26"), P.Series (P.1 is a 20" bike), and
Radio and Haro lines (exact model names).

Checked and left out: Octane One Hooner (29" trail), Maxxis Holy Roller,
Kenda Small Block 8, Haro BMF 26, Elite Outlaw 26, Fit and S&M 26" wheelsets,
SE Landing Gear 26 fork. Nothing from the maker or store calls them dirt jump.

## Stores (audit, 2026-12-24)

- Almost every marked-down dirt jump item was already read, just not labelled.
- Added: Bicycle Warehouse `dirt-jumper-bikes`; Cambria `bmx-tires` and
  `schwalbe` (26" DTH and Billy Bonkers aren't in its sale collections).
- At full price on that date, listed as soon as they are marked down: Trek
  Ticket DJ, Specialized P.3, Halo Chaos DJ wheels, DMR Moto DJ, Deity
  Streetsweeper, S&M Big Jumper, NS Metropolis, Kenda 3-Sixty.
- Not read: Jenson USA, Dan's Comp and Competitive Cyclist block automated
  readers. We don't work around that.
- evo is read on every MTB run. On 2026-12-24 that was 5,517 products, 487 of
  them marked down and in stock, none dirt jump.

## Specs

Filters reuse the existing wheel size, tire width, travel, axle and frame
size. Top tube, chainstay, dropout and bottom bracket appear only in prose on
about ten bikes and frames, so they have no filter: it would hide most of the
matching deals.

## Shops the owner named (2026-12-25)

| Site | Verdict |
|---|---|
| The Path (Tustin, CA) | **Added to MTB** from its clearance bikes and frames (~77). The Pivot Point Dirt Jumper is back in stock at $1,099, was $1,799. Its product page says shipping is $150; the store policy says $100 for bikes under $1,500. US only. A bike counts only when The Path tags it "Eligible to ship" or its page says it ships; new Transition bikes are in-store only, so they stay out |
| Stash Cycles (Bellingham, WA) | **Added to MTB** (owner, 2026-12-25), its dirt jumper frames collection only. Its robots.txt allows collections to general crawlers and shuts out AI crawlers by name (ClaudeBot, GPTBot and about 40 more), so only the scraper reads it; Claude doesn't open its pages. The store files the whole collection as dirt jump, so its frames count without a model match. Listings that say pickup or in-store only stay out; its shipping terms were not checked. It had the Banshee Amp frameset at $499, was $699 |
| Gravity Coalition (Midway, UT) | **Skipped: bikes are pickup.** Both Santa Cruz Jackal 4.1 builds say "Built to order in our shop, pickup available at Gravity Coalition Midway". Its help page leaves bikes out of free shipping and says to "plan on swinging by the shop to pick up your oversized item". No page offers bike shipping. Look again if it starts to |

## New stores: probed (2026-12-24)

The owner approved one run of "Stores - Probe Candidates" (Actions run
51566794066, 21 sites). The promising sale pages were then read by hand; the
owner asked for the five discount shops to be read product by product the same
day. None sold enough marked-down dirt jump gear online to earn its own reader.

| Site | Platform | Dirt jump on sale that day |
|---|---|---|
| GT | Shopify | LaBomba 24 and 26 frames at 50% off, but dealer-only: the page has "Find a dealer" and no cart. The other LaBombas are sold out |
| Treefort Bikes | Own site | One adult bike: Specialized P.4 ($1,550, was $2,100). The P.1 is 20" |
| Transition | Own site | PBJ 24, a youth bike ($449, was $649); kids' bikes don't count |
| The Path | Shopify | Pivot Point, sold out that day; back in stock on 2026-12-25 and added, see above |
| Chromag US | Shopify | Monk Blem, sold out, no regular price |
| Fairdale, Odyssey, Sunday (one shop) | Shopify | No Hareraiser on sale, but 51 marked-down BMX products. Added to BMX as Full Factory; a marked-down Hareraiser would show under Dirt Jump |
| Marin | Shopify | No bikes on sale |
| DMR, Spank | Shopify | Nothing marked down in the sale collection sampled |
| Commencal US, Canyon | Salesforce Commerce | Not a feed we can read simply; no Absolut in Commencal's component sale |
| Radio, S&M, NS, Deity | Mixed | No sale section found |
| Performance Bike | Own site | Nothing marked down that is in stock: 3 dirt jump bikes at full price, the P.4 frame ($324.99, was $549.99) sold out, Circus forks on back order. Its robots.txt closes search pages |
| Nashbar | Own site | Category pages did not load for us. It shares category numbers with Performance Bike, so expect the same stock |
| ModernBike | Own site | One Manitou Circus Expert tapered fork ($449.99, was $574.99, one left) and a DTH tire at 9% off. Radio 26" bikes sold out |
| Pro Bike Supply | Shopify | A DTH tire at 8% off, which other stores we read list at about the same price. No bike, frame or fork marked down |
| Planet Cyclery | Shopify | DTH tires at 6 to 8% off. Titles and prices match Cambria's, which we read, and both are in Paso Robles, so it would mostly repeat Cambria. Norco Rampage and SE DJ Ripper at full price |
| Verde | - | Site didn't answer |
| Woods Room | - | No website found, not probed |

Look again if GT sells direct, or Treefort or Transition mark down more.
Affiliate programs haven't been checked, and joining one needs the owner's
approval.
