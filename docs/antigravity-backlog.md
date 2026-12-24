# Antigravity backlog: December 6, 2026

All page UI goes to Antigravity, on a trial basis (owner, 2026-12-06: "all ui to antigravity, for now on a trial basis"). Codex's old queue is `docs/codex-backlog-2026-11-07.md`: tasks 1–32 and 34–38 are done, and its unbuilt tasks 33 and 39 are listed below. Their full briefs stay in that file.

Do the tasks in order, one PR each, with both PR checks green before review. The owner merges.

**Read first:**
- `CLAUDE.md`: the standing rules.
- `docs/menu-wireframe.md`: the menu map and its rules. Change the wireframe first, then the code.

**Keep unchanged everywhere:**
- URL parameter names. Old links must keep working; add aliases instead.
- `localStorage` keys (`salesscraper2.*` included, even after the repo is renamed).
- The saved-view format.
- Stored data files (`previous_data.json`, `price_history.json`).
- Claude's files: `sports/headings.py`, `stores/`, `sports/`, `search_index.py`, `top_deals.py`.
- Data contracts: `#catalogJson`, `#technicalCatalog`, `navigation/*.json`. Claude's search index reads `#catalogJson` (PR #434), so ask before changing its shape.

**Built files are no longer committed (track 8 step 2, 2026-12-14):** `index.html`, `navigation/`, `discover/` and every `sale_items_chart.html`/`history.json`/`catalog.json` are built at deploy by `ci/build_site.py` and ignored by git. The split data files stay off in the deploy until the shell waits for them (`docs/catalog-deploy-review.md` finding 1, #519). Edit the sources (`page.js`, `page.css`, `mobile.css`, `previews/`), not the `navigation/` copies, and don't commit `python -m previews.publish` output. Tests that need the built site use `built_site.site()`.

**Owner rules that apply to UI:**
- **Filters stay fully visible** (owner, 2026-11-29): they're the site's key differentiator. Don't tuck them under "More filters" or hide them by default.
- **Top deals tab:** after BMX, never first or above the tabs (rule 10 in the wireframe).
- **Parked until the owner asks:** rendering the catalog on the homepage instead of in the frame, Product/Offer structured data, "Ships to" by country, live Shopify search UI.

**Tests:** `python -m unittest` and the browser checks in `ci/` (pattern: `ci/check_category_navigation.cjs`). New Python test files go in the `_config.yml` exclude list. Check every change at 390 px and 1280 px.

---

## A1. Publisher pages for AvantLink (was Codex task 39)
The owner wants to apply to AvantLink soon. The full brief is task 39 in `docs/codex-backlog-2026-11-07.md`:
- About, How it works, Contact, Privacy, Terms, Affiliate disclosure and Guides pages, plus a 404 page.
- Sitemap and Search Console.
- Policy text from `docs/publisher/policy-drafts.md`. Contact is alerts@shreddeals.com, never `deals@`.

Close #332 when it merges.

## A2. "Didn't work?" on promo codes (was Codex task 33)
The Worker endpoint is live in code (`POST /v1/promo-report`; migration 0003 needs the owner's Deploy Worker run). The full brief is task 33 in the Codex backlog.

## A3. Desktop cards: 4–5 columns, readable
**Why** (Antigravity's review): at 1280 px the grid has 8 columns of ~123 px. Names, stores and the average line are cut off (`Quasi Dream 8.25"...`, `Sourceboa...`), while phone cards are easier to read than desktop ones.

**Wanted:**
- **Width:** a minimum card width of about 220 px, so 1280 px shows 4–5 columns and 1600 px about 6. Phones keep today's 2 columns.
- **Text:** names wrap to two lines before truncating. Store and "Found" lines don't cut words mid-way.
- **Photos:** a fixed-ratio photo box (`object-fit: contain` on a light background), so mixed photo shapes and dark backgrounds don't make rows uneven. Keep the lazy loading.

**Keep:** card content and order, the sort, and `CARD_PAGE_SIZE` paging.

## A4. Quick view on desktop
**Why:** phones have a Quick view (price history chart, 90-day average, all-time low), but desktop cards don't offer it.

**Wanted:** the same Quick view on desktop, from a button on the card (visible on hover and keyboard focus) and from the table row. The card's main link still goes to the store.

## A5. Table view at 1280 px
**Why:** the table overflows sideways at 1280 px, cutting off `TRACKED AT PRICE` and `SCORE`, and the sticky header covers row 1 when scrolling.

**Wanted:**
- **Fit:** the table fits 1280 px without sideways scrolling: tighter columns, wrapped names, and less important columns dropped at narrower widths (not Price or Score).
- **Header:** the sticky header never covers a row.

## A6. Less chrome above the first deals
**Why:** the first cards start at y ≈ 295 px, lower on MTB, whose 30-store strip wraps to 3 rows.

**Wanted:**
- **Store strip:** one row, with "+N more" that opens the rest. The store filters in the sidebar stay fully visible; this is only the strip.
- **Shopper wording:**
  - "vs previous scrape" (`page.py` `#changePrefix`, `page.js`) becomes "Since last update".
  - "last scan 20 hours ago" becomes "Updated 20h ago".
  - Element ids stay.
- **Space:** move the cards up where spacing allows, without hiding filters or the promo strip.

## A7. Top deals: search and suggestions
**Why:**
- On Top deals, "See all 827 results" goes to `?sport=top&q=helmet` but the 60 cards shown aren't filtered.
- Suggestions came out all Skate, though MTB and Ski had 10× more matches.

**Wanted:**
- **See all:** on Top deals, "See all" lists the matches by sport, each linking to that sport's page with the query (the cross-sport links of task 35). Or it filters the Top deals cards when they match. Pick the clearer one and say which in the PR.
- **Suggestions:** spread suggestions across sports in proportion to their matches, at least one from each sport that has any.

## A8. Phone snags (390 px)
- **Tabs:** the category button (`Decks 643 ▾`) sits on top of the Top deals tab.
- **Popover:** switching to Top deals can leave the previous sport's category popover open; close it on any tab switch.
- **Promo strip:** its "→ 2 more" button overlaps the last promo chip.

## A9. Same top-right buttons on every sport
**Why:** Subscribe is enabled on Skate but disabled on Ski, Snowboard, MTB and BMX, and Explore only appears on MTB.

**Wanted:**
- **Explore:** show it on every sport, or none. Say which in the PR.
- **Subscribe:** its label and the alerts form copy read ShredDeals, not SkateDeals (`page.js`: the Subscribe button's `aria-label`, "Get general SkateDeals deal emails", the consent line).
- **"Why N?" popover off Skate:** only Skate decks earn popular-size points. On other sports `item.why.p` now has three entries (discount, lowest, drop). When it does, `buildWhyElement` leaves out the "Popular size" row and says "Discount, historical low and recent drop are the whole score." The footer and the Score column tip already say this (Claude's PR).
- **Leave alone:** which sports enable Subscribe. Alert delivery isn't on yet, and Claude is checking the Turnstile ("The captcha check failed") error on the Worker side.

## A10. Old brand links keep working
**Why:** pages now show one spelling per brand (Claude's PR, owner review 2026-12-06). For example "FA" → "Fucking Awesome", "Death Wish" → "Deathwish", "Gsport" → "G-Sport". A link or saved view with `brand=FA` would otherwise match nothing.

**Data:** `#catalogJson` has `brandRenames`, `{old label: label shown}`, listing the labels this build respelled. It's missing when nothing was respelled.

**Wanted:** when a URL or saved view names a brand that isn't in the list but is a key of `brandRenames`, pick the renamed brand. Don't rewrite or rename the parameter, and keep the saved-view format.

**Tests:** `?brand=FA` on a fixture with `brandRenames: {"FA": "Fucking Awesome"}` selects Fucking Awesome.

## A11. "Weekly Top deals" in the Subscribe form
**Why:** the weekly Top deals email (owner, 2026-12-07; Claude's PR adds the Worker rule and the sender).

**Data:** a rule `{"kind": "weekly"}`, optionally with `"sports": ["mtb", "ski", ...]` and `"max_price"`. See `docs/alerts-api.md`, "`weekly`". One per subscriber (`one_weekly_only`); it can sit next to the daily `digest` and watches.

**Wanted:**
- **Form:** in the Subscribe form, a "Weekly Top deals (Fridays)" choice next to the daily deals email. Checked, it adds `{"kind": "weekly"}`; unchecked, it removes it.
- **Sports:** optionally, sport chips that fill `sports` (none chosen means every sport).
- **Manage page:** the alerts manage page shows and edits the same choice.

**Keep:** the `localStorage` keys and the saved-view format; filters stay fully visible.

**Tests:** a mocked `PUT /v1/preferences` gets the weekly rule; unchecking removes it; it works at 390 px.

---

## Wave C: Filter revamp (owner, 2026-12-07)
Full audit and findings: `docs/wave-c-filter-audit-report.md`. Update its Section 8 **Resolution Log** as each PR lands.

### C-A1 (P0). Snowboard `All products` `data-for` gating
**Why:** `page.py` stamps `data-for` on Ski, BMX, and MTB technical sections (`ski_section_owners`, `bmx_section_owners`, `mtb_section_owners`) but omits Snowboard (`0/18`), dumping all 25 filter sections (`4,690 px` tall sidebar) onto Snowboard `All products` vs `651 px` on Ski/MTB.

**Wanted:** Replace the 3 sport-specific helpers in `page.py` with one generic `sport_section_owners(sport, key)` driven from `sports.facets.definitions_for(sport)` and `sports.headings.headings(sport)` (keeping backwards-compatible aliases and BMX's intentional `kind` unmarked). Add regression tests covering Snowboard and all non-default sports.

### C-A2 (P0). Frontend filter correctness bundle (Skate Helmets, `paintCompare`, `part` guard)
**Why:** Three verified live UI filter defects:
1. Skate `Helmets` opens an empty `Size(0)` section because `SPEC_FACETS` (`page.js:679`) hardcodes `part: "Protection"`, skipping `Helmets` rows.
2. `SportSpecFilters.paintCompare` (`previews/sport-filters.js:229`) queries `.avg-price` instead of `.was-price`, so variant compare prices never update on cards.
3. Passing `undefined` instead of `row.dataset.part` into `SportSpecFilters.allows()` lets a mis-typed `technicalCatalog.part` (like Ski's `Armada ARV 84 Short Skis 2025`) bypass every category filter and skew chip counts by +1.

**Wanted:** Support multi-part `parts: ["Protection", "Helmets"]` in `SPEC_FACETS`, query `.was-price, .avg-price` in `paintCompare`, pass authoritative `row.dataset.part` into `SportSpecFilters.allows()` / `counts()`, refresh published `navigation/` assets, and add Python + JS regression tests.

### C-A3 (P1). MTB & Ski filter responsiveness optimization
**Why:** Single technical filter clicks take `747–926 ms` on MTB Tires (`6,703` rows) and `494–926 ms` on Ski (`5,490` rows); picking 3 MTB widths takes `2,698 ms`, and `Clear All` takes `536–1,137 ms`.

**Wanted:** Partition/index rows by `part` in `page.js` and `previews/sport-filters.js`, eliminate off-category DOM reads/writes during `applyFilters()`, and capture reproducible before-and-after measurements on identical production-scale catalogs and multi-filter combinations (`MTB 29" + Tubeless + 2.4/2.5/2.6" + Clear All`, `Ski 170–179 cm + 85–94/95–104 mm + Clear All`). Keep scenarios reusable (`ci/bench_filter_latency.cjs`) so Codex (`C-X2`) can incorporate them into the Performance Drift Monitor (`ci/performance_browser.cjs` / `ci/performance_metrics.py`).

### C-A4 (P1). Sidebar usability polish (visual proposal first)
**Rule:** Present visual proposals to the owner **before** implementing code. Comprehensive, visible filters (Tactics-inspired and expanded) are a core ShredDeals differentiator — do **not** hide useful filtering capabilities merely to reduce sidebar height.



### C-A5 (P2). Skate: Bearing type filter, helmet Certification and MIPS
**Why:** Skate's ABEC filter matches 0 of 25 bearings; today's bearings are sold as Skate Rated, Swiss, Ceramic or Bronson G2/G3 (audit M3). Skate Helmets also has no Certification or MIPS filters, unlike MTB, BMX and Ski (audit H3).

**Data (Claude, Wave C C-C3 Skate PR):**
- `part_specs.bearing_types(name)` returns every type a bearing's name states, in `part_specs.BEARING_TYPES` order: `Ceramic`, `Swiss`, `Skate Rated`, `Bronson G3`, `Bronson G2`, `ABEC rated`. "Bones Ceramic Super Reds" is Ceramic and Skate Rated. It covers 24 of the 25 stored bearings; the miss is a bearings-and-wax bundle.
- `sports.protection.fields(name, sport="skate", default="Helmets")` gives `certification` and `rotational` for helmets, as on the other sports. Stored helmets today: 8 of 25 state a certification, 1 states MIPS. That's sparse, so this filter is lower value.

**Wanted:**
- **Bearing type:** add a Skate Bearings section from `bearing_types` (several values per listing, like deck shape). Keep the `abec` URL parameter and `abecs` state working: old `abec=7` links still select the ABEC-rated bearings that print 7. Hide the ABEC section while it has no listings, which `_gated` may already do.
- **Helmets:** add Certification and MIPS sections on Skate Helmets, from the protection fields. Per the standing rule, use new URL parameters and leave existing ones unrenamed.
- **Tests:** chip counts match the results at 1280 px and 390 px.

### C-A6 (P1). Make the header search instant-preview check reliable
**Why:** `ci/check_header_search.cjs` → `checkInstantPreview` sometimes times out with `waiting for locator('#shellSuggestions').locator('.search-preview-result').nth(4) to be visible`. It runs on fixture indexes routed inside the test, so data changes can't cause it, but it has failed once and passed on re-run on #465, #466 and #483. A red run that only means "re-run me" hides real failures.

**Wanted:**
- Find why the 5th preview result sometimes doesn't render within 30 s. Candidates:
  - a race between the `fill('prime')` debounce and the lazy `cards-<sport>.json` fetch;
  - the popup closing on a focus or blur change;
  - the routed fixture arriving after the render pass.
- Fix the page or the test's waiting, not the timeout. For example, wait for the request to `cards-*.json` to finish, or for a "results ready" signal from the page.
- Don't skip or loosen the assertions: 5 results, their prices, one cards fetch per sport.
- Prove it by running the check 20 times in a row green in CI or locally, and note that in the PR.

### C-A7 (P1). Show Cloudflare's error code when the captcha fails
**Why:** On 2026-12-09, Subscribe on the owner's phone showed only "Unable to connect to website" in the widget and "The captcha check failed. Try again." in the form. The real cause was Turnstile error **110200** (domain not authorized). It was found only by rendering the widget from CI (Store probe → `turnstile: yes`). The widget's `error-callback` receives that code, but `renderTurnstileWidget` in `page.js` drops it.

**Wanted:**
- Pass the code into the message, e.g. "The captcha check failed (Cloudflare error 110200). Try again."
- For 110200 only, add: "This is a site setup problem, not your browser."
- For the 600xxx/300xxx client-side codes, add a short hint: "Try turning off Private Relay or a content blocker."
- Keep the existing messages' wording otherwise.
- **Tests:** mock `turnstile.render` to call `error-callback("110200")` and check the message, at 390 px too.

### C-A8 (P1). Color swatches on cards (owner, 2026-12-09)
**Why:** The owner saw evo's swatch rows, where tapping a color changes the card's photo, even on phones, and wants them here. A probe of the Shopify sale feeds (2026-12-09, Store probe → `swatches: yes`) found:
- **Coverage:** about 9% of sale products have 2+ colors on sale, and 90% of those have a photo per color. That's mostly Ski, Snowboard and MTB shops: Utah Ski, Aspen, Willis, Mike's Bikes, Powers BMX, Race Face, G-Form.

**Data (Claude, in this PR):** a listing's `#catalogJson` entry (later `catalog.json`) can carry `sw`:
- **Format:** `[[color, image_url, price, was], ...]`, in the store's order, 2 to 12 entries.
- **What's in it:**
  - only colors on sale that pass the sport's own listing rules at their own price;
  - every color has its own photo;
  - price is that color's cheapest on-sale variant.
- **No `sw` means no swatches.** Skip a card without it.

**Wanted:**
- **Swatch row:** under the photo, show up to 4 small thumbnails (the color's own image), then "+N". At 390 px it should look like evo's: 36–44 px tap targets, and the selected swatch outlined.
- **Tapping a swatch:**
  - swaps the card photo to that image;
  - swaps the price and was-price to that color's;
  - sets the card's link to the product page.
  - This is page state only: no new URL parameter, and no change to saved views or `localStorage` keys.
- **Quick view:** show the same row, with the color name as text.
- **Page weight:** load swatch images lazily (`loading="lazy"`), small. Shopify CDN URLs take a `width=` parameter, e.g. `&width=96`.
- **Accessibility:** buttons with `aria-label="<color>, $<price>"` and `aria-pressed` on the selected one.
- **Tests:**
  - a fixture listing with `sw` shows the row;
  - a tap swaps the image and price;
  - a listing without `sw` is unchanged, at 1280 px and 390 px.

---

## Wave D: Next-Level Promo & Site-Sale Engine (owner, 2026-12-13)
Full architecture, additive `promos.json` contract (`kind`, `requirement`, `categories`, `extracted_by`), and resolution log: **`docs/wave-d-promo-engine.md`**.

### D-A1 (P0). Sport promo strip upgrade (scope, tags, urgency, category-aware ranking)
**Why:** Today's strip hides scope (`sitewide`, `Extra 20% off`, `Free account`, `Ends today/tomorrow`) inside `ⓘ` or omits it, and sorts narrow single-category brands (`G-Form`) ahead of full-line sitewide offers (`SkateWarehouse`) even while browsing `Skate > Decks`.

**Wanted:**
- **Inline scope & tags:** Surface concise scope right on each chip (`20% off sitewide`, `Extra 15% off`), plus compact semantic pills for `Free account` (`requirement: "free_account"` or `kind: "member_full_price"`) and urgency (`Ends today` / `Ends tomorrow` computed client-side from `data-ends`).
- **Category-aware ordering:** Stamp `data-categories` (from additive `promo.categories` or inferred from which headings that store actually stocks in the sport's catalog) and `data-kind`; when a category heading is active, order sitewide and matching-category promos ahead of unrelated narrow-category promos while keeping all offers visible in the strip.
- **Visual hierarchy & layout invariants:** Distinct subtle styling for automatic sitewide, member full-price, and code offers in light & dark mode; preserve single-row `36–40 px` chip height, `0 px` horizontal overflow, and every existing `ci/audit_sports.cjs` assertion (dismissal, copy, "Didn't work?", store filter, expiration, `1280 px` and `390 px`).
- **Published assets:** Run `python3 -m previews.publish` so `navigation/page.{js,css}`, `navigation/mobile.css`, and `index.html` stay synced.

### D-A2 (P1). Top deals active sitewide promos strip
**Why:** `Top deals` (`?sport=top`) currently shows 0 active sitewide promos even when major flagship sales are live.

**Wanted:** Once Claude's `D-C4` publishes active sitewide/high-impact promos in the Top deals feed (`navigation/top-deals.json` or sibling feed), render a compact dismissible promo strip above the Top deals grid matching the sport strip's design language at `1280 px` and `390 px`.


---

### P1. Crossover badge styling (owner, 2026-12-18; `docs/protection-policy.md`)
**Why:** Protection gear made for another sport (hockey girdles and shoulder pads, equestrian back protectors, moto armor, G-Form's padded basketball tank) is now listed by the body zone it protects. Each such listing carries a badge, `["crossover", "HOCKEY GEAR"]` (labels: `HOCKEY GEAR`, `EQUESTRIAN GEAR`, `MOTO GEAR`, `TEAM SPORT GEAR`), in the record's `badges`, so it renders as `.pill.pill-crossover` with the base pill style today.

**Wanted:**
- A distinct, quiet `.pill-crossover` style in light and dark mode (not the deal colors: it's information, not a deal signal), on cards, table rows and Quick view.
- A short tooltip or `title`: "Made for hockey; protects the same zones as our sport's armor."
- No new URL parameter, saved-view or `localStorage` change. Keep 1280 px and 390 px layouts and `ci/audit_sports.cjs` passing.

---

### Done by Claude: Dirt Jump UI (2026-12-24, 1.1; `docs/dirt-jump.md`)
Small shell edits, listed so the two of us don't collide:
- **Category menu** (`previews/navigation.js` `refreshCategories`): entries from `sport.menuFilters` open a filter over all products. Buttons have `data-filter`, not `data-part`.
- **Global search:** `uniqueOffers` shows an offer listed under several sports once; `.gs-sport-tags` holds one tag per sport. Any new result count should use `countOffers`, not `matches.length`.
- **Fixed:** the "N stores" badge on grouped results never showed, because the shell read `groupedOffers` and the module writes `groupOffers`.
