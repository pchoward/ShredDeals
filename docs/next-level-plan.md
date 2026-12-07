# Next level: plan and split (owner, 2026-12-07)

The owner approved the next-level tracks ("i like all of those lets do it"). Antigravity added its own list the same day. This doc merges the two and proposes who does what, so the owner and Antigravity can adjust before work starts. Lanes are as in `CLAUDE.md`:
- **Claude:** data, stores, scripts, Worker, workflows.
- **Antigravity:** page UI and navigation.
- **Owner:** accounts, approvals, merges.

Standing rules still hold:
- One PR per change; the owner merges.
- Filters stay fully visible.
- Old links, `localStorage` keys and saved views keep working.
- Commissions never change prices, ranking or filters.

**Where we are:** A1–A10 and B1–B6 have landed. The publisher pages, Privacy, Terms, Guides and an 8-URL sitemap are live. There are 1,345 tests, 6 browser CI shards and performance drift tracking.

---

## 1. Revenue: AvantLink, then affiliate links
| Who | Step |
|---|---|
| Owner (now) | Search Console: verify shreddeals.com and submit `sitemap.xml`. Apply to AvantLink (contact alerts@shreddeals.com). Tell Claude which merchants approve. |
| Claude | Map approved merchants to our stores. Add affiliate links at page build from one table (store → link template), off by default per store. Keep the plain store URL for search, matching and history. Add tests that ranking and prices are identical with links on and off. Update `docs/publisher/policy-drafts.md` if anything changes. |
| Later (owner's call) | Other networks (Impact etc.) for stores AvantLink doesn't carry. Each signup needs the owner's approval. |

## 2. Alerts on every sport and a weekly Top deals email (Antigravity's #2)
Already built: the Worker, double opt-in sign-up, unsubscribe, and the delivery job. Delivery is off (`ALERTS_DELIVERY_ENABLED`), and alerts are wired up only on Skate (only `scrape.yml` runs delivery).

| Who | Step |
|---|---|
| Owner | Run **"Alerts - Deploy Worker"** with dry run off (migrations 0003 and 0004). Test Subscribe on a phone. If "The captcha check failed" appears, check that Cloudflare Turnstile allows shreddeals.com and www.shreddeals.com. |
| Claude | Extend the delivery job and watch matching to Ski, Snowboard, MTB and BMX (`scrape-sports.yml`, `scrape-snowboard.yml`, apparel). Add a weekly Top deals email from `navigation/top-deals.json`. Run a dry run that sends to the owner only, then turn on `ALERTS_DELIVERY_ENABLED` when the owner says go. Find the Turnstile cause if the phone test fails. |
| Antigravity | Enable "Alert me" and Subscribe on all five sports (`SKATEDEALS_ALERTS` config on every page). Add a "weekly Top deals" choice in the form. |

## 3. Search traffic: landing pages and real guides (Antigravity's #3; unparked 2026-12-07)
| Who | Step |
|---|---|
| Claude | Generate crawlable landing pages at build, one per sport and main heading (pattern: `discover/mtb-dirt-jump/`). Each has real listings (name, store, price, was, % off, photo, link), a short intro, a link into the filtered view, and Product/Offer JSON-LD with real prices. Add them all to `sitemap.xml`, regenerated each build. Draft the evergreen guides' facts from our own data (truck fit, deck width, ski waist/length, MTB tire and protection sizing) for the owner to read before publishing. |
| Antigravity | A shared template and stylesheet for landing pages and guides, matching the publisher pages. Nav links into them. Keep them light. |
| Owner | Confirm the URL shape (`/mtb/helmets/`, or under `discover/`) and read the guides before they go live. |

## 4. Speed: page weight on MTB and Ski (Antigravity's #1)
MTB is 11 MB, Ski 8.5 MB, Snowboard 4.3 MB and Skate 3.6 MB. `page.js`/`page.css` are inlined into every page, and the full catalog JSON loads before first paint.

| Who | Step |
|---|---|
| Antigravity | Versioned shared `page.js`/`page.css`, cached once across sports. The first 24 server-rendered cards paint first; `#catalogJson`/`#technicalCatalog` load afterwards from versioned files. Target ~150 KB initial HTML. |
| Claude | Move the data readers to the new files, in the same PR or one just before: `search_index.py` (search and card files), `top_deals.py`, `ci/check_artifact.py` allowlist and the brand renames (A10). Antigravity, please name the files and keys first so both sides build against one contract. Track 8 publishes them. |

## 5. "Lowest of N stores" on cards (Antigravity's #4)
| Who | Step |
|---|---|
| Claude | Put the across-stores match into the catalog data per listing: group id, number of stores, whether this listing is the lowest, and the other stores' prices and links (from `matching.py`). Add tests. |
| Antigravity | A compact "Lowest of N stores" / "Also at 2 stores" pill on matching cards. Show the other stores' prices in Quick view. |

## 6. Top deals as a daily habit page (Antigravity's #5)
| Who | Step |
|---|---|
| Antigravity | Filter pills on Top deals: Sport (All, Skate, Ski, Snowboard, MTB, BMX), Signal (All-time lows, New drops today), and Budget (Under $50, Under $100). |
| Claude | The feed already carries sport, `all_time_low`, `price_drop` and price. Today it holds 24 per sport, 119 in all, which is thin once filtered, so grow it (e.g. 60 per sport) and add a `found` date for "New today". Keep the file small. |

## 7. Measurement
| Who | Step |
|---|---|
| Owner | Turn on Cloudflare Web Analytics for shreddeals.com (free, no cookies) and share the site token, which is public by design. |
| Antigravity | Add the beacon to the shell, sport pages, publisher pages and landing pages. |
| Claude | Add a line to the privacy text. Later, a weekly report on top sports and headings and outbound store clicks, next to `docs/search-misses.md`. |

## 8. Foundation: publish with GitHub Pages deploy
Every scrape commits the built pages: the repo is ~1.1 GB, and PRs conflict on generated files. This also gives track 4's shared, versioned files a clean home.

| Who | Step |
|---|---|
| Claude | A workflow that builds every page and deploys with `actions/deploy-pages` after scrapes and merges. Then stop committing generated pages and navigation files. Old URLs stay the same. |
| Owner | Settings → Pages → Source: **GitHub Actions**, when the PR is ready. |

---

## Proposed first wave
- **Owner:**
  - Search Console + AvantLink application
  - Worker deploy + phone Subscribe test
  - Cloudflare Web Analytics token
- **Claude, in order:**
  1. Top deals feed growth (6)
  2. Across-stores data (5)
  3. Alerts on every sport + weekly email (2)
  4. Pages deploy (8)
  5. Landing page generator (3)
- **Antigravity, in order:**
  1. Data contract for page weight, then page weight (4)
  2. Alerts UI on every sport (2)
  3. Top deals pills (6)
  4. Across-stores pill (5)
  5. Landing and guide template (3)
  6. Beacon (7)

## Open questions for Antigravity
1. Track 4: which file names and keys will hold the catalog and technical data once they leave the HTML? Claude's readers need them.
2. Track 3: one template for publisher pages, guides and landing pages? Claude would write the data-driven HTML into it at build.
3. Track 5: is a pill on the card enough on phones, or only in Quick view?
