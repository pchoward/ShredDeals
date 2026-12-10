# Store newsletter sign-ups

Owner's checklist (2026-12-10). Sign `deals@shreddeals.com` up for each store's email list, so code and in-cart sales reach the promo check even when the store's homepage doesn't spell them out (SkateWarehouse's Dec 8 "20% off sitewide" was missed that way).

## Before you start
1. **Route `deals@` to your own inbox:** Cloudflare → shreddeals.com → Email → Email Routing → Routes → `deals@shreddeals.com` → **Send to an email** (your address). Confirmation emails then reach you.
2. Sign up in batches. On each store's site the form is usually in the page footer ("Sign up for emails" / "Join the list"). Skip any text-message (SMS) box.
3. Open each confirmation email and click its link. Some stores send none.
4. When a batch is done, switch the route back to **Send to a Worker** → `skatedeals-alerts`.
5. Tell Claude which ones you finished. Claude adds each store's sending domain to the Worker (`worker/src/newsletters.js`) and the promo check (`promos.py`), then you run **Alerts - Deploy Worker** once. Mail from a store that isn't listed there is dropped.

Tick the box here (or tell Claude) as you go.

## Already subscribed
- [x] Jenson USA, Dan's Comp, Competitive Cyclist, Universal Cycles, 45NRTH (2026-11-29)
- [ ] **SkateWarehouse**: https://www.skatewarehouse.com (skate). Approved 2026-12-10; the Worker side is in PR #495.

## 1. Shops (most likely to run code or in-cart sales)
- [ ] **Albe's BMX**: https://www.albes.com (bmx)
- [ ] **Aspen Ski and Board**: https://aspenskiandboard.com (ski, snowboard)
- [ ] **Bicycle Warehouse**: https://bicyclewarehouse.com (mtb)
- [ ] **Bike Mart**: https://www.bikemart.com (mtb)
- [ ] **Bikes Online**: https://www.bikesonline.com (bmx, mtb)
- [ ] **Cambria**: https://cambriabike.com (bmx, mtb)
- [ ] **CCS**: https://shop.ccs.com (bmx, skate)
- [ ] **Christy Sports**: https://www.christysports.com (ski)
- [ ] **Circuit BMX**: https://www.circuitbmx.com (bmx)
- [ ] **Colorado Cyclist**: https://www.coloradocyclist.com (bmx, mtb)
- [ ] **Empire BMX**: https://www.empirebmx.com (bmx)
- [ ] **evo**: https://www.evo.com (mtb, skate, ski)
- [ ] **Exodus**: https://exodusrideshop.com (bmx, skate, snowboard)
- [ ] **Fanatik**: https://www.fanatikbike.com (mtb)
- [ ] **Gear West**: https://www.gearwest.com (ski)
- [ ] **Kinetic**: https://kineticskateboarding.com (bmx, skate)
- [ ] **Meseroll**: https://meserollshop.com (bmx)
- [ ] **Mike's Bikes**: https://mikesbikes.com (mtb)
- [ ] **NHS**: https://nhsskatedirect.com (skate)
- [ ] **Peter Glenn**: https://www.peterglenn.com (ski, snowboard)
- [ ] **Powers BMX**: https://www.powersbmx.com (bmx)
- [ ] **Ski Essentials**: https://www.skiessentials.com (ski)
- [ ] **Skipro**: https://skipro.com (ski, snowboard)
- [ ] **SoCal**: https://socalskateshop.com (bmx, skate)
- [ ] **Source BMX US**: https://us.sourcebmx.com (bmx)
- [ ] **Sourceboards**: https://www.sourceboards.com (skate)
- [ ] **Sparky's Brands**: https://www.sparkysbrands.com (bmx)
- [ ] **SPoT**: https://skateparkoftampa.com (bmx, skate)
- [ ] **Tactics**: https://www.tactics.com (bmx, skate, snowboard)
- [ ] **TGM**: https://tgmskateboards.com (bmx, skate)
- [ ] **The House**: https://www.the-house.com (ski)
- [ ] **The Lost Co.**: https://www.thelostco.com (mtb)
- [ ] **The Pro Ski and Ride**: https://theproskiandride.com (ski, snowboard)
- [ ] **Utah Ski**: https://www.utahskis.com (ski, snowboard)
- [ ] **Willis Ski and Board**: https://www.willisskiandboard.com (ski, snowboard)
- [ ] **Worldwide Cyclery**: https://www.worldwidecyclery.com (mtb)
- [ ] **Zeitbike**: https://www.zeitbike.com (bmx, mtb, skate, ski)
- [ ] **Zumiez**: https://www.zumiez.com (skate)

## 2. Brand stores (their own products; sales are usually marked down on the site, so these matter less)
- [ ] **187 Killer Pads**: https://www.187killerpads.com (bmx, skate)
- [x] **45NRTH**: https://www.45nrth.com (mtb)
- [ ] **7iDP**: https://7idp.com (bmx, mtb)
- [ ] **7mesh**: https://www.7mesh.com (mtb)
- [ ] **Alpinestars**: https://www.alpinestars.com (mtb)
- [ ] **Bern**: https://www.bernunlimited.com (mtb, ski)
- [ ] **Dakine**: https://www.dakine.com (ski)
- [ ] **Deathgear**: https://www.deathgearproducts.com (bmx, skate)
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
- [x] **Universal Cycles**: https://www.universalcycles.com (mtb)

Not listed: stores not currently read (Skate Deluxe and Muir Skate are disabled).
