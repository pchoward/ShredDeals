# Store newsletter sign-ups

Reconciled against live `deals@shreddeals.com` Worker intake (`promo-check.yml` run `50278841108`, **2026-12-18 10:44 UTC**) and Grok's Phase 2 signup report (**2026-12-18 5:43 AM ET**):

- **64 allowlisted retailers** in `worker/src/newsletters.js` and `promos.py` (**67 direct sender domains** including `bernhelmets.com`, `demon-united.com`, and `sparkysdistribution.com`, plus **52 cryptographically pinned Shopify `shopId`s**).
- **Worker intake live health:** `confirm_forwarding_configured: true`, `drops_table_ok: true` (migration `0005` verified live — caught `sparkysdistribution.com`, `campaign-preferences.com`, and `yotpo-loyalty.com`).
- **26 stores verified delivering in Worker** (up from **19 → 26**, **+7 new stores** in Phase 2: `SkateWarehouse`, `Ski Essentials`, `Skipro`, `Bern`, `TGM`, `Haro`, `Kali` — with `TGM`, `Haro`, and `Kali` double-opt-in confirmations forwarded automatically via the Worker to Gmail!).
- **3 verified in Gmail only** (`Exodus`, `Worldwide Cyclery`, `The Pro Ski and Ride`).
- **21 stores submitted in Phase 2 awaiting first email** (15 showed store confirmation page; 6 of those asked for email confirmation with none seen yet in Worker or drops — check Cloudflare Email Routing → Activity log / allow delayed delivery; 1 dropped on `sparkysdistribution.com` now fixed).
- **8 stores submitted with no recorded confirmation text** (including `Deathgear`, whose Squarespace confirmation from shared domain `campaign-preferences.com` was dropped as expected).
- **4 stores open / not submitted** (`Peter Glenn` reloaded silently, `Bike Mart` SMS-gated, `Gear West` name-fix hold, plus `Circuit BMX` & `Empire BMX` with no newsletter form).

## Verified receiving mail in Worker (26 / 64)
Verified in live D1 intake (`2026-12-18`; 45-day lookback, 115 stored emails):

### Original batch (2026-11-29) — 5 stores
- [x] **Competitive Cyclist** (`b.` / `orders.competitivecyclist.com`) — 32 mails, active offers (Summit+ paid, skipped)
- [x] **Jenson USA** (`hello@jensonusa.com`) — 20 mails, historical offers
- [x] **Dan's Comp** (`n.danscomp.com` / `t.danscomp.com`) — 11 mails, active offers
- [x] **45NRTH** (`45nrth.com`) — 5 mails (fresh mail Dec 17)
- [x] **Universal Cycles** (`universalcycles.com`) — 1 mail (gone silent since Dec 4; sends link-only stub)

### Phase 1 batch (Dec 10–12) — 14 stores
- [x] **Cambria**: https://cambriabike.com (bmx, mtb) — `email@cambriabike.com`, 7 mails, active offers
- [x] **CCS**: https://shop.ccs.com (bmx, skate) — `ccs@email.ccs.com`, 6 mails
- [x] **Zumiez**: https://www.zumiez.com (skate) — `help@zumiez.com`, 4 mails
- [x] **Albe's BMX**: https://www.albes.com (bmx) — `sales@albes.com`, 3 mails
- [x] **Colorado Cyclist**: https://www.coloradocyclist.com (bmx, mtb) — `campaign@m.coloradocyclist.com`, 3 mails, active offers
- [x] **Bikes Online**: https://www.bikesonline.com (bmx, mtb) — `sales@bikesonline.com`, 2 mails
- [x] **Christy Sports**: https://www.christysports.com (ski) — `news@christysports.com`, 2 mails (fresh mail Dec 17)
- [x] **Fanatik**: https://www.fanatikbike.com (mtb) — `sales@fanatikbike.com`, 2 mails (fresh mail Dec 17)
- [x] **NHS**: https://nhsskatedirect.com (skate) — `customerservice@nhsskatedirect.com`, 2 mails *(loyalty mail from `yotpo-loyalty.com` rightly dropped)*
- [x] **SPoT**: https://skateparkoftampa.com (bmx, skate) — `info@skateparkoftampa.com`, 2 mails
- [x] **evo**: https://www.evo.com (mtb, skate, ski) — `hello@evo.com`, 1 mail
- [x] **SoCal**: https://socalskateshop.com (bmx, skate) — `socalskateshop.com`, 1 mail, active offer
- [x] **Tactics**: https://www.tactics.com (bmx, skate, snowboard) — `help@tactics.com`, 1 mail
- [x] **Utah Ski**: https://www.utahskis.com (ski, snowboard) — `prostaff@utahskis.com`, 1 mail

### Phase 2 batch (Dec 18) — 7 newly verified in Worker!
- [x] **SkateWarehouse**: https://www.skatewarehouse.com (skate) — *welcome received in Worker Dec 18 09:50 UTC*
- [x] **Ski Essentials**: https://www.skiessentials.com (ski) — *welcome received in Worker Dec 18 09:50 UTC*
- [x] **Skipro**: https://skipro.com (ski, snowboard) — *welcome received in Worker Dec 18 09:43 UTC*
- [x] **Bern**: https://bernhelmets.com (mtb, ski) — *welcome received in Worker Dec 18 09:52 UTC via newly allowlisted `bernhelmets.com`*
- [x] **TGM**: https://tgmskateboards.com (bmx, skate) — *confirmation received & forwarded Dec 18 09:43 UTC; confirmed by owner*
- [x] **Haro**: https://www.harobikes.com (bmx) — *confirmation forwarded Dec 18 10:17 UTC; confirmed & welcome received 10:21 UTC*
- [x] **Kali**: https://www.kaliprotectives.com (bmx, mtb) — *confirmation forwarded Dec 18 10:17 UTC; confirmed & welcome received 10:21 UTC*

## Verified in Gmail only — monitoring in Worker (3 / 64)
- [ ] **Exodus**: https://exodusrideshop.com (bmx, skate, snowboard) — `store+1818329147@g.shopifyemail.com` pinned in live Worker (`402d371ebee5`); awaiting next campaign.
- [ ] **Worldwide Cyclery**: https://www.worldwidecyclery.com (mtb) — Gmail verified Dec 10–11 (`info@worldwidecyclery.com`); clean `_dmarc`, 0 Worker drops; monitoring.
- [ ] **The Pro Ski and Ride**: https://theproskiandride.com (ski, snowboard) — Gmail welcome Dec 10 (`orders@theproskiandride.com`); clean `_dmarc`, 0 Worker drops; monitoring.

## Action required after Worker redeploy (1 / 64)
- [ ] **Sparky's Brands**: https://www.sparkysbrands.com (bmx) — *Live drop caught Dec 18 10:28 UTC from `sparkysdistribution.com` (`Confirm you want to receive email marketing`).* Added `sparkysdistribution.com` to `SENDERS`; redeploy Worker and re-submit `/pages/newsletter` once so confirmation forwards cleanly.

## Phase 2 submitted — store page confirmed, awaiting first email (21 / 64)
*(None appeared in `newsletters` or `newsletter_drops` by Dec 18 10:44 UTC — meaning zero Worker rejections. Either silent single-opt-in awaiting next blast, delayed welcome/confirm queue, already profiled from Dec 10, or blocked upstream in Cloudflare Email Routing — check Cloudflare Dashboard → Email Routing → Activity log for the 6 double-opt-in stores marked below.)*

### Shops (8)
- [ ] **Meseroll**: https://meserollshop.com (bmx, skate) — store page confirmed Dec 18; duplicate `_dmarc` mitigated in live Worker (`shopId=14905954` pinned).
- [ ] **Bicycle Warehouse**: https://bicyclewarehouse.com (mtb) — store page confirmed Dec 18.
- [ ] **Mike's Bikes**: https://mikesbikes.com (mtb) — store page confirmed Dec 18 (`shopId=1638563907` pinned).
- [ ] **Sourceboards**: https://www.sourceboards.com (skate) — store page confirmed Dec 18 (`shopId=23893049424` pinned).
- [ ] **The House**: https://www.the-house.com (ski) — store page confirmed Dec 18.
- [ ] **Aspen Ski and Board**: https://aspenskiandboard.com (ski, snowboard) — store page confirmed Dec 18 (`shopId=9654642` pinned).
- [ ] **The Lost Co.**: https://www.thelostco.com (mtb) — store page confirmed Dec 18 (`shopId=1813741668` pinned).
- [ ] **Source BMX US**: https://us.sourcebmx.com (bmx) — store page confirmed Dec 18 (`shopId=22283288640` pinned).

### Brand stores — store page confirmed, no confirmation requested (7)
- [ ] **EVOC**: https://evocsports.us (mtb, ski) — store page confirmed Dec 18.
- [ ] **Fasthouse**: https://www.fasthouse.com (mtb) — store page confirmed Dec 18.
- [ ] **7mesh**: https://www.7mesh.com (mtb) — store page confirmed Dec 18.
- [ ] **Alpinestars**: https://www.alpinestars.com (mtb) — store page confirmed Dec 18.
- [ ] **G-Form**: https://www.g-form.com (bmx, mtb, skate) — store page confirmed Dec 18.
- [ ] **Troy Lee Designs**: https://www.troyleedesigns.com (bmx, mtb) — store page confirmed Dec 18.
- [ ] **Kink**: https://www.kinkbmx.com (bmx) — store page confirmed Dec 18 (`shopId=2786459757` pinned).

### Brand stores — asked for email confirmation, none seen in Worker or drops yet (6)
*(Check Cloudflare Email Routing → Activity log to see whether upstream rejected or nothing was sent.)*
- [ ] **Race Face**: https://www.raceface.com (mtb) — asked for email confirm Dec 18; 0 Worker mails, 0 drops.
- [ ] **7iDP**: https://7idp.com (bmx, mtb) — asked for email confirm Dec 18; 0 Worker mails, 0 drops.
- [ ] **187 Killer Pads**: https://www.187killerpads.com (bmx, skate) — asked for email confirm Dec 18; 0 Worker mails, 0 drops.
- [ ] **Smith**: https://www.smithoptics.com (mtb, ski) — asked for email confirm Dec 18; 0 Worker mails, 0 drops.
- [ ] **Shredly**: https://shredly.com (mtb) — asked for email confirm Dec 18; 0 Worker mails, 0 drops.
- [ ] **Demon**: https://demon-united.com (bmx, mtb, skate, ski) — asked for email confirm Dec 18; `demon-united.com` + `shopId=7165935673` live; 0 Worker mails, 0 drops.

## Phase 2 submitted — no confirmation text recorded on site (8 / 64)
*(0 Worker mails by Dec 18 10:44 UTC; only Deathgear had a Worker drop.)*
- [ ] **Deathgear**: https://www.deathgearproducts.com (bmx, skate) — *Squarespace confirmation from shared domain `campaign-preferences.com` (`Confirm your subscription to DEATHGEAR PRODUCTS SK8`) dropped Dec 18 10:10 UTC (shared ESP domain not broadly allowlisted; Deathgear promos are already read directly from site).*
- [ ] **Kinetic**: https://kineticskateboarding.com (bmx, skate) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.
- [ ] **Dakine**: https://www.dakine.com (ski) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.
- [ ] **Triple 8**: https://www.triple8.com (bmx, skate, ski) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.
- [ ] **Endura**: https://www.endurasport.com (mtb) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.
- [ ] **Powers BMX**: https://www.powersbmx.com (bmx) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.
- [ ] **Zeitbike**: https://www.zeitbike.com (bmx, mtb, skate, ski) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.
- [ ] **Willis Ski and Board**: https://www.willisskiandboard.com (ski, snowboard) — submitted Dec 18, no site confirmation, 0 Worker mails/drops.

## Open / skipped / no newsletter form (5 / 64)
- [ ] **Peter Glenn**: https://www.peterglenn.com (ski, snowboard) — manual signup reloaded silently; 0 Worker mails/drops.
- [ ] **Bike Mart**: https://www.bikemart.com (mtb) — popup requires mobile phone; no email-only form seen (not submitted).
- [ ] **Gear West**: https://www.gearwest.com (ski) — **Hold (name fix):** signed up Dec 10 under personal name; awaiting first email with unsubscribe/preferences link.
- [ ] **Circuit BMX**: https://www.circuitbmx.com (bmx) — no newsletter signup form (contact form only).
- [ ] **Empire BMX**: https://www.empirebmx.com (bmx) — no newsletter signup form (contact form only).

Not listed: stores currently disabled in scrapers (`Skate Deluxe`, `Muir Skate`).
