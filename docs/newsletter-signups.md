# Store newsletter sign-ups

Reconciled against live `deals@shreddeals.com` Worker intake and Grok's independent subscription audit (**2026-12-17**):

- **64 allowlisted retailers** in `worker/src/newsletters.js` and `promos.py` (**66 direct sender domains** including legacy + current domains for Bern & Demon, plus **52 cryptographically pinned Shopify `shopId`s** for `store+<shopId>@[g.|t.]shopifyemail.com`).
- **22 verified historical senders** across Gmail + Worker; **19 currently active in Worker** (96 stored emails as of Dec 17; 3+ previously active Gmail senders had not yet appeared in the Worker snapshot).
- **25 silent multi-brand shops** (including 20 requiring attention/retry and 1–2 with no obvious homepage signup form) + **20 silent brand stores**.

## Rollout Order (Do Not Retry Signups Before Steps 1–2!)
To permanently handle double-opt-in confirmations **without ever rerouting `deals@shreddeals.com` back to Gmail**:

1. **Owner — Configure permanent confirmation forwarding (one-time):**
   - Verify your personal destination email under **Cloudflare Dashboard → `shreddeals.com` → Email → Email Routing → Destination addresses**.
   - In GitHub **Settings → Secrets and variables → Actions → Variables**, set `WORKER_CONFIRM_FORWARD_TO` to that verified address.
2. **Owner — Deploy the updated Worker once:**
   - Run **Actions → Alerts - Deploy Worker** (`dry_run = false`).
   - This activates:
     - Permanent confirmation forwarding (`CONFIRM_FORWARD_TO`) with observable failure logging (`confirm_unconfigured` / `confirm_forward_failed`).
     - Cryptographically pinned Shopify shared-sender validation (`SHOPIFY_SHOPS`, 52 retailers including **Exodus**, **Circuit BMX**, **Aspen Ski and Board**, **Willis Ski and Board**) requiring strict `shopifyemail.com` DMARC pass + exact numeric `shopId`.
     - Updated domains for **Bern** (`bernhelmets.com`) and **Demon** (`demon-united.com`), plus DKIM fallback for no-DMARC shops (`Circuit BMX`, `Deathgear`, `Exodus`).
     - Live Worker intake health metadata in `docs/promo-health.md` (`confirmation forwarding enabled; drop logging (0005) verified`).
3. **Verify readiness in `docs/promo-health.md` (next `promo-check.yml` run):**
   - Confirm `## Inbox` reports `confirmation forwarding enabled; drop logging (0005) verified`.
4. **Grok / Owner — Run signup retries in batches:**
   - Start with Section 1 (Tier 1 flagship shops first). Skip SMS/text-message boxes.
   - Click each forwarded confirmation email as it arrives in your verified inbox while `deals@shreddeals.com` stays permanently pointed at the `skatedeals-alerts` Worker.
   - Check `## Dropped mail` in `docs/promo-health.md` after each batch: any retailer mailing from a new domain or unmapped Shopify ID appears there immediately (`unknown_sender`, `not_authenticated`, `shopify_unmapped_shop`).

## Confirmed & actively receiving mail in Worker (19 / 64)
Verified in live D1 intake (`2026-12-17`; 45-day lookback):

### Original batch (2026-11-29)
- [x] **Competitive Cyclist** (30 mails, active offers)
- [x] **Jenson USA** (20 mails, historical offers)
- [x] **Dan's Comp** (11 mails, active offers)
- [x] **45NRTH** (4 mails; last mail 2026-12-06)
- [x] **Universal Cycles** (1 mail; last mail 2026-12-04 — note: sends a link-only stub to `universalcycles.com/newsletter/index.php` rather than full offer text)

### Dec 10–12 Grok / owner signup batch (14 delivering in Worker)
- [x] **Cambria**: https://cambriabike.com (bmx, mtb) — 6 mails, active offers
- [x] **CCS**: https://shop.ccs.com (bmx, skate) — 4 mails
- [x] **Colorado Cyclist**: https://www.coloradocyclist.com (bmx, mtb) — 3 mails, active offers
- [x] **Zumiez**: https://www.zumiez.com (skate) — 3 mails
- [x] **Albe's BMX**: https://www.albes.com (bmx) — 2 mails
- [x] **Bikes Online**: https://www.bikesonline.com (bmx, mtb) — 2 mails
- [x] **NHS**: https://nhsskatedirect.com (skate) — 2 mails
- [x] **SPoT**: https://skateparkoftampa.com (bmx, skate) — 2 mails
- [x] **Christy Sports**: https://www.christysports.com (ski) — 1 mail
- [x] **evo**: https://www.evo.com (mtb, skate, ski) — 1 mail
- [x] **Fanatik**: https://www.fanatikbike.com (mtb) — 1 mail
- [x] **SoCal**: https://socalskateshop.com (bmx, skate) — 1 mail, active offer (site blocks plain HTTP with 403, so newsletter is primary source)
- [x] **Tactics**: https://www.tactics.com (bmx, skate, snowboard) — 1 mail
- [x] **Utah Ski**: https://www.utahskis.com (ski, snowboard) — 1 mail

## 1. Silent multi-brand shops — priority for next Grok / owner batch (25 remaining)
All stores below had **0 received mails in the Worker** as of 2026-12-17 (3 of these previously emailed Gmail during the Dec 10–12 window; re-check after Worker redeploy).

### Tier 1 — Flagship / high promo value
- [ ] **SkateWarehouse**: https://www.skatewarehouse.com (skate) — high priority; homepage occasionally omits cart-applied details
- [ ] **Worldwide Cyclery**: https://www.worldwidecyclery.com (mtb) — Shopify `shopId=3497357` pinned
- [ ] **Source BMX US**: https://us.sourcebmx.com (bmx) — Shopify `shopId=22283288640` pinned
- [ ] **Ski Essentials**: https://www.skiessentials.com (ski) — Shopify `shopId=67051356456` pinned
- [ ] **Peter Glenn**: https://www.peterglenn.com (ski, snowboard) — blocks plain HTTP; verify signup in browser
- [ ] **The House**: https://www.the-house.com (ski)
- [ ] **Mike's Bikes**: https://mikesbikes.com (mtb) — Shopify `shopId=1638563907` pinned
- [ ] **The Lost Co.**: https://www.thelostco.com (mtb) — Shopify `shopId=1813741668` pinned
- [ ] **Skipro**: https://skipro.com (ski, snowboard) — Shopify `shopId=56820203697` pinned
- [ ] **TGM**: https://tgmskateboards.com (bmx, skate) — Shopify `shopId=66041708586` pinned
- [ ] **Sourceboards**: https://www.sourceboards.com (skate) — Shopify `shopId=23893049424` pinned
- [ ] **Zeitbike**: https://www.zeitbike.com (bmx, mtb, skate, ski) — Shopify `shopId=22809293` pinned

### Tier 2 — Additional multi-brand shops
- [ ] **Aspen Ski and Board**: https://aspenskiandboard.com (ski, snowboard) — Shopify native mail; `shopId=9654642` pinned
- [ ] **Bicycle Warehouse**: https://bicyclewarehouse.com (mtb) — Shopify `shopId=2861214` pinned
- [ ] **Bike Mart**: https://www.bikemart.com (mtb) — Shopify `shopId=70589284605` pinned
- [ ] **Circuit BMX**: https://www.circuitbmx.com (bmx) — no `_dmarc` DNS record + Shopify native mail; DKIM fallback + `shopId=457862` pinned
- [ ] **Empire BMX**: https://www.empirebmx.com (bmx) — *no newsletter form identified on homepage* (`shopId=55413964887` pinned if found)
- [ ] **Exodus**: https://exodusrideshop.com (bmx, skate, snowboard) — *uses Shopify shared sender (`store+1818329147@g.shopifyemail.com`)* + no `_dmarc`; pinned & unblocked once Worker is deployed
- [ ] **Gear West**: https://www.gearwest.com (ski) — Shopify `shopId=56476205256` pinned
- [ ] **Kinetic**: https://kineticskateboarding.com (bmx, skate) — Shopify `shopId=2673063` pinned
- [ ] **Meseroll**: https://meserollshop.com (bmx, skate) — Shopify `shopId=14905954` pinned
- [ ] **Powers BMX**: https://www.powersbmx.com (bmx) — Shopify `shopId=6897043` pinned
- [ ] **Sparky's Brands**: https://www.sparkysbrands.com (bmx) — Shopify `shopId=61155442917` pinned
- [ ] **The Pro Ski and Ride**: https://theproskiandride.com (ski, snowboard) — Shopify `shopId=27477311577` pinned
- [ ] **Willis Ski and Board**: https://www.willisskiandboard.com (ski, snowboard) — Shopify native mail; `shopId=62160011469` pinned

## 2. Silent brand stores (20 remaining — lower priority, not yet subscribed)
Their sales are usually marked down directly on site, so newsletters matter less than multi-brand shops.
- [ ] **187 Killer Pads**: https://www.187killerpads.com (bmx, skate)
- [ ] **7iDP**: https://7idp.com (bmx, mtb)
- [ ] **7mesh**: https://www.7mesh.com (mtb)
- [ ] **Alpinestars**: https://www.alpinestars.com (mtb)
- [ ] **Bern**: https://bernhelmets.com (mtb, ski) — *domain changed from `bernunlimited.com`; both domains + Shopify `shopId=2793799739` allowlisted*
- [ ] **Dakine**: https://www.dakine.com (ski)
- [ ] **Deathgear**: https://www.deathgearproducts.com (bmx, skate) — *no `_dmarc` DNS record; unblocked by Worker DKIM fallback once deployed*
- [ ] **Demon**: https://demon-united.com (bmx, mtb, skate, ski) — *domain changed from `demonunited.com`; both domains + Shopify `shopId=7165935673` allowlisted*
- [ ] **Endura**: https://www.endurasport.com (mtb)
- [ ] **EVOC**: https://evocsports.us (mtb, ski)
- [ ] **Fasthouse**: https://www.fasthouse.com (mtb)
- [ ] **G-Form**: https://www.g-form.com (bmx, mtb, skate)
- [ ] **Haro**: https://www.harobikes.com (bmx)
- [ ] **Kali**: https://www.kaliprotectives.com (bmx, mtb)
- [ ] **Kink**: https://www.kinkbmx.com (bmx)
- [ ] **Race Face**: https://www.raceface.com (mtb)
- [ ] **Shredly**: https://shredly.com (mtb)
- [ ] **Smith**: https://www.smithoptics.com (mtb, ski)
- [ ] **Triple 8**: https://www.triple8.com (bmx, skate, ski)
- [ ] **Troy Lee Designs**: https://www.troyleedesigns.com (bmx, mtb)

Not listed: stores currently disabled in scrapers (`Skate Deluxe`, `Muir Skate`).
