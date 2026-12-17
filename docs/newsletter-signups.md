# Store newsletter sign-ups

Reconciled against live `deals@shreddeals.com` intake on **2026-12-17** (64 allowlisted retailers in `worker/src/newsletters.js` and `promos.py`: **19 active**, **0 gone silent**, **45 never received**).

## Before signing up new stores
1. **Enable automatic confirmation forwarding (recommended — no need to pause the Worker):**
   - Add a GitHub repository variable `WORKER_CONFIRM_FORWARD_TO` set to your verified Cloudflare Email Routing destination address, then run **Alerts - Deploy Worker** once.
   - The Worker will continue ingesting all newsletters to D1 AND automatically forward double-opt-in confirmation emails to you.
   - *(Fallback if `WORKER_CONFIRM_FORWARD_TO` is unset: temporarily switch Cloudflare → `shreddeals.com` → Email → Email Routing → `deals@shreddeals.com` to **Send to an email**, click confirmations, then switch back to **Send to a Worker** → `skatedeals-alerts`.)*
2. **Sign up in batches** (start with Section 1 — high-value multi-brand shops). On each site the form is usually in the footer or a welcome modal. Skip SMS/text-message boxes.
3. **Click every confirmation link.** Most Klaviyo / Mailchimp shops require double opt-in before sending promotional mail.
4. **Domain allowlist is already populated for all 64 stores below** in `worker/src/newsletters.js` and `promos.py` (including DKIM authentication fallback for the 3 stores without DMARC records). If a store sends from a new third-party subdomain, it will appear under `## Dropped mail` in `docs/promo-health.md`.

## Confirmed & actively receiving mail (19 / 64)
Verified in live D1 intake (`2026-12-17`; 45-day lookback):

### Original batch (2026-11-29)
- [x] **Competitive Cyclist** (30 mails, active offers)
- [x] **Jenson USA** (20 mails, historical offers)
- [x] **Dan's Comp** (11 mails, active offers)
- [x] **45NRTH** (4 mails; last mail 2026-12-06)
- [x] **Universal Cycles** (1 mail; last mail 2026-12-04 — note: sends a link-only stub to `universalcycles.com/newsletter/index.php` rather than full offer text)

### Dec 10–12 Grok / owner signup batch (14 newly delivering)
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
All stores below have **0 received mails** as of 2026-12-17. Either never submitted, double-opt-in confirmation was missed after `deals@` returned to Worker (while `WORKER_CONFIRM_FORWARD_TO` was unset), or previously blocked by missing DMARC (noted below).

### Tier 1 — Flagship / high promo value
- [ ] **SkateWarehouse**: https://www.skatewarehouse.com (skate) — high priority; homepage occasionally omits cart-applied details
- [ ] **Worldwide Cyclery**: https://www.worldwidecyclery.com (mtb)
- [ ] **Source BMX US**: https://us.sourcebmx.com (bmx)
- [ ] **Ski Essentials**: https://www.skiessentials.com (ski)
- [ ] **Peter Glenn**: https://www.peterglenn.com (ski, snowboard) — blocks plain HTTP; verify signup in browser
- [ ] **The House**: https://www.the-house.com (ski)
- [ ] **Mike's Bikes**: https://mikesbikes.com (mtb)
- [ ] **The Lost Co.**: https://www.thelostco.com (mtb)
- [ ] **Skipro**: https://skipro.com (ski, snowboard)
- [ ] **TGM**: https://tgmskateboards.com (bmx, skate)
- [ ] **Sourceboards**: https://www.sourceboards.com (skate)
- [ ] **Zeitbike**: https://www.zeitbike.com (bmx, mtb, skate, ski)

### Tier 2 — Additional multi-brand shops
- [ ] **Aspen Ski and Board**: https://aspenskiandboard.com (ski, snowboard)
- [ ] **Bicycle Warehouse**: https://bicyclewarehouse.com (mtb)
- [ ] **Bike Mart**: https://www.bikemart.com (mtb)
- [ ] **Circuit BMX**: https://www.circuitbmx.com (bmx) — *no `_dmarc` DNS record; unblocked by Worker DKIM fallback once deployed*
- [ ] **Empire BMX**: https://www.empirebmx.com (bmx) — *no obvious newsletter form on homepage; check checkout/footer*
- [ ] **Exodus**: https://exodusrideshop.com (bmx, skate, snowboard) — *no `_dmarc` DNS record; unblocked by Worker DKIM fallback once deployed*
- [ ] **Gear West**: https://www.gearwest.com (ski)
- [ ] **Kinetic**: https://kineticskateboarding.com (bmx, skate)
- [ ] **Meseroll**: https://meserollshop.com (bmx, skate)
- [ ] **Powers BMX**: https://www.powersbmx.com (bmx)
- [ ] **Sparky's Brands**: https://www.sparkysbrands.com (bmx)
- [ ] **The Pro Ski and Ride**: https://theproskiandride.com (ski, snowboard)
- [ ] **Willis Ski and Board**: https://www.willisskiandboard.com (ski, snowboard)

## 2. Silent brand stores (20 remaining — lower priority)
Their sales are usually marked down directly on site, so newsletters matter less than multi-brand shops.
- [ ] **187 Killer Pads**: https://www.187killerpads.com (bmx, skate)
- [ ] **7iDP**: https://7idp.com (bmx, mtb)
- [ ] **7mesh**: https://www.7mesh.com (mtb)
- [ ] **Alpinestars**: https://www.alpinestars.com (mtb)
- [ ] **Bern**: https://www.bernunlimited.com (mtb, ski)
- [ ] **Dakine**: https://www.dakine.com (ski)
- [ ] **Deathgear**: https://www.deathgearproducts.com (bmx, skate) — *no `_dmarc` DNS record; unblocked by Worker DKIM fallback once deployed*
- [ ] **Demon**: https://www.demonunited.com (bmx, mtb, skate, ski)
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
