# Store newsletter sign-ups

Reconciled against live `deals@shreddeals.com` Worker intake (`promo-check.yml` run `49953364850`), live DNS/Shopify checks, and Grok's independent Gmail + Worker subscription audit (**2026-12-17**):

- **64 allowlisted retailers** in `worker/src/newsletters.js` and `promos.py` (**66 direct sender domains** including legacy + current domains for Bern & Demon, plus **52 cryptographically pinned Shopify `shopId`s** for `store+<shopId>@[g.|t.]shopifyemail.com`).
- **22 verified historical senders** across Gmail + Worker (**19 currently active in Worker** with 96 stored emails; **3 Gmail-only**: `Worldwide Cyclery`, `The Pro Ski and Ride`, `Exodus`).
- **20 shops needing action** (1 confirm pending: `Sourceboards`; 15 quiet/no mail yet including 1 on hold: `Gear West`; 4 Captcha-loop retries ready).
- **2 shops with no newsletter form identified** (`Circuit BMX` contact form only; `Empire BMX` no form in HTML).
- **20 brand stores not yet started** (lower priority; sales usually marked down on site).

## Rollout Order (Do Not Retry Signups Before Steps 1–3!)
`deals@shreddeals.com` now stays **permanently routed to the `skatedeals-alerts` Worker** — no temporary redirect back to Gmail is required:

1. **Owner — Set `WORKER_CONFIRM_FORWARD_TO` (one-time):**
   - Verify your destination email under **Cloudflare Dashboard → `shreddeals.com` → Email → Email Routing → Destination addresses**.
   - In GitHub **Settings → Secrets and variables → Actions → Variables**, set `WORKER_CONFIRM_FORWARD_TO` to that verified address.
2. **Owner — Deploy the Worker once:**
   - Run **Actions → Alerts - Deploy Worker** (`dry_run = false`) to deploy `main` (`PR #582` + `PR #583`).
   - Activates: permanent confirmation forwarding (with `confirm_unconfigured` / `confirm_forward_failed` alerts), 52 cryptographically pinned Shopify `shopId`s (including **Exodus** `1818329147` and **Meseroll** `14905954`), **Bern** (`bernhelmets.com`) and **Demon** (`demon-united.com`), DKIM fallback for no-DMARC / duplicate-DMARC shops (`Deathgear`, `Exodus`, `Circuit BMX`, `Meseroll`), and 64% tracking-URL cleanup.
3. **Verify readiness in `docs/promo-health.md` (next `promo-check.yml` run):**
   - Confirm `## Inbox` displays: `confirmation forwarding enabled; drop logging (0005) verified; 66 domains, 52 pinned Shopify shop IDs.`
4. **Grok / Owner — Run Phase 2 signup retries in priority order:**
   - Start with **Skate/BMX footwear priorities** (`SkateWarehouse`, `Kinetic`, `TGM`, `Meseroll`) + Tier 1 shops, then Tier 2. Skip SMS/phone boxes and paid/account-gated programs (`Alpinestars Membership`, `Competitive Cyclist Summit+`).
   - Click forwarded confirmations in your verified inbox while `deals@shreddeals.com` stays on the Worker.
   - Check `## Dropped mail` in `docs/promo-health.md` after each batch for any unexpected sender domain or `shopify_unmapped_shop` ID.

## Verified receiving mail in Worker (19 / 64)
Verified in live D1 intake (`2026-12-17`; 45-day lookback):

### Original batch (2026-11-29)
- [x] **Competitive Cyclist** (`b.` / `orders.competitivecyclist.com`) — 30 mails, active offers (Summit+ paid, skipped)
- [x] **Jenson USA** (`hello@jensonusa.com`) — 20 mails, historical offers
- [x] **Dan's Comp** (`n.danscomp.com` / `t.danscomp.com`) — 11 mails, active offers
- [x] **45NRTH** (`45nrth.com`) — 4 mails (brand store; quiet since Dec 6; single valid `_dmarc`)
- [x] **Universal Cycles** (`universalcycles.com`) — 1 mail (quiet since Dec 4; sends link-only stub to `universalcycles.com/newsletter/index.php`)

### Dec 10–12 Grok / owner batch (14 delivering in Worker)
- [x] **Cambria**: https://cambriabike.com (bmx, mtb) — `email@cambriabike.com`, 6 mails, active offers
- [x] **CCS**: https://shop.ccs.com (bmx, skate) — `ccs@email.ccs.com`, 4 mails
- [x] **Colorado Cyclist**: https://www.coloradocyclist.com (bmx, mtb) — `campaign@m.coloradocyclist.com`, 3 mails, active offers
- [x] **Zumiez**: https://www.zumiez.com (skate) — `help@zumiez.com`, 3 mails
- [x] **Albe's BMX**: https://www.albes.com (bmx) — `sales@albes.com` (confirmed via `g.shopifyemail.com`), 2 mails
- [x] **Bikes Online**: https://www.bikesonline.com (bmx, mtb) — `sales@bikesonline.com`, 2 mails
- [x] **NHS**: https://nhsskatedirect.com (skate) — `customerservice@nhsskatedirect.com`, 2 mails *(note: `yotpo-loyalty.com` loyalty mail intentionally not allowlisted)*
- [x] **SPoT**: https://skateparkoftampa.com (bmx, skate) — `info@skateparkoftampa.com`, 2 mails
- [x] **Christy Sports**: https://www.christysports.com (ski) — `news@christysports.com`, 1 mail (Dec 13; Dec 10–12 Gmail mails were welcome drip; clean `_dmarc` `p=quarantine`, 0 Worker drops)
- [x] **evo**: https://www.evo.com (mtb, skate, ski) — `hello@evo.com`, 1 mail (member deals account-gated, handled on site)
- [x] **Fanatik**: https://www.fanatikbike.com (mtb) — `sales@fanatikbike.com`, 1 mail
- [x] **SoCal**: https://socalskateshop.com (bmx, skate) — `socalskateshop.com`, 1 mail, active offer (site blocks HTTP 403; newsletter is primary source)
- [x] **Tactics**: https://www.tactics.com (bmx, skate, snowboard) — `help@tactics.com`, 1 mail
- [x] **Utah Ski**: https://www.utahskis.com (ski, snowboard) — `prostaff@utahskis.com`, 1 mail

## Verified in Gmail only — monitor after Worker redeploy (3 / 64)
- [ ] **Exodus**: https://exodusrideshop.com (bmx, skate, snowboard) — *Gmail verified sender `store+1818329147@g.shopifyemail.com`*; **exact `shopId=1818329147` now pinned in Worker (`PR #583`)** + DKIM fallback. Monitor after Worker deploy; retry only if still silent after 7d.
- [ ] **Worldwide Cyclery**: https://www.worldwidecyclery.com (mtb) — *Gmail verified `info@worldwidecyclery.com` Dec 10–11*; clean `_dmarc` (`p=quarantine`), 0 Worker drops Dec 14–17, `shopId=3497357` pinned. Monitor next broadcast; retry if silent after 7d.
- [ ] **The Pro Ski and Ride**: https://theproskiandride.com (ski, snowboard) — *Gmail verified `orders@theproskiandride.com` (welcome Dec 10)*; clean `_dmarc` (`p=none`), 0 Worker drops, `shopId=27477311577` pinned. Low send frequency; monitor before retrying.

## 1. Shops needing action — Phase 2 Grok / owner batch (20 remaining)

### Confirm pending (1)
- [ ] **Sourceboards**: https://www.sourceboards.com (skate) — Shopify confirmation arrived Dec 10 (`info@sourceboards.com`); unconfirmed. Retry via Klaviyo flyout (`shopId=23893049424` pinned).

### High-priority Skate & BMX footwear / flagship retries (8)
- [ ] **SkateWarehouse**: https://www.skatewarehouse.com (skate) — *top priority*; HTTP 403 on fetch; needs browser signup to `deals@shreddeals.com`.
- [ ] **Meseroll**: https://meserollshop.com (bmx, skate) — *high priority BMX/Skate footwear*; Klaviyo flyout (email required, name optional). **DNS root cause found:** `meserollshop.com` publishes 2 duplicate `_dmarc` records (RFC 7489 `dmarc=none`/permerror) — now unblocked by Worker DKIM fallback + pinned `shopId=14905954` once deployed!
- [ ] **Kinetic**: https://kineticskateboarding.com (bmx, skate) — *high priority Skate footwear*; Klaviyo popup (email only); `shopId=2673063` pinned.
- [ ] **TGM**: https://tgmskateboards.com (bmx, skate) — *high priority Skate footwear*; Klaviyo flyout (email only); `shopId=66041708586` pinned.
- [ ] **Source BMX US**: https://us.sourcebmx.com (bmx) — *ready for browser retry* (Captcha loop Dec 10); Shopify newsletter section + Klaviyo/Attentive (`shopId=22283288640` pinned).
- [ ] **Ski Essentials**: https://www.skiessentials.com (ski) — footer "Sign up for exclusive deals" (`shopId=67051356456` pinned).
- [ ] **Peter Glenn**: https://www.peterglenn.com (ski, snowboard) — BigCommerce footer/popup; verify in browser.
- [ ] **The House**: https://www.the-house.com (ski) — footer email + opt-in checkbox.

### Additional shop retries (10)
- [ ] **The Lost Co.**: https://www.thelostco.com (mtb) — *ready to retry* (email-only Shopify footer form; `shopId=1813741668` pinned).
- [ ] **Willis Ski and Board**: https://www.willisskiandboard.com (ski, snowboard) — *ready to retry* (email-only Shopify footer form; `shopId=62160011469` pinned).
- [ ] **Sparky's Brands**: https://www.sparkysbrands.com (bmx) — *ready to retry* (footer form & `/pages/newsletter`, email only; `shopId=61155442917` pinned).
- [ ] **Mike's Bikes**: https://mikesbikes.com (mtb) — footer email-only form; Shopify confirmation now forwarded automatically via pinned `shopId=1638563907`.
- [ ] **Skipro**: https://skipro.com (ski, snowboard) — Klaviyo embed (`shopId=56820203697` pinned).
- [ ] **Aspen Ski and Board**: https://aspenskiandboard.com (ski, snowboard) — script-loaded form; re-check in browser (`shopId=9654642` pinned).
- [ ] **Bicycle Warehouse**: https://bicyclewarehouse.com (mtb) — use non-phone Klaviyo popup (`shopId=2861214` pinned).
- [ ] **Bike Mart**: https://www.bikemart.com (mtb) — script-loaded form; re-check in browser (`shopId=70589284605` pinned).
- [ ] **Powers BMX**: https://www.powersbmx.com (bmx) — script-loaded form; re-check in browser (`shopId=6897043` pinned).
- [ ] **Zeitbike**: https://www.zeitbike.com (bmx, mtb, skate, ski) — script-loaded form; re-check in browser (`shopId=22809293` pinned).

### On hold (1)
- [ ] **Gear West**: https://www.gearwest.com (ski) — **Hold (name fix):** signed up Dec 10 under personal name; never emailed. Email-only Klaviyo popup won't overwrite stored name — wait for first email's preferences link or send profile-deletion request (`shopId=56476205256` pinned).

## 2. Shops with no newsletter form identified (2)
- [ ] **Circuit BMX**: https://www.circuitbmx.com (bmx) — contact form only; no newsletter signup found (DKIM fallback + `shopId=457862` already ready if one is added).
- [ ] **Empire BMX**: https://www.empirebmx.com (bmx) — no form seen in HTML; verify in browser (`shopId=55413964887` already ready if found).

## 3. Brand stores — not started, lower priority (20)
Their sales are usually marked down directly on site, so newsletters matter less than multi-brand shops.
- [ ] **187 Killer Pads**: https://www.187killerpads.com (bmx, skate) — email-only embed (skip SMS popup)
- [ ] **7iDP**: https://7idp.com (bmx, mtb) — email-only embed
- [ ] **7mesh**: https://www.7mesh.com (mtb) — email-only embed (tick consent)
- [ ] **Alpinestars**: https://www.alpinestars.com (mtb) — pick MTB category; skip account Membership
- [ ] **Bern**: https://bernhelmets.com (mtb, ski) — *domain changed from `bernunlimited.com`; both domains + `shopId=2793799739` allowlisted*
- [ ] **Dakine**: https://www.dakine.com (ski) — footer "Join the club" (skip SMS popups)
- [ ] **Deathgear**: https://www.deathgearproducts.com (bmx, skate) — Squarespace newsletter block; no `_dmarc` DNS record (unblocked by Worker DKIM fallback)
- [ ] **Demon**: https://demon-united.com (bmx, mtb, skate, ski) — *domain changed from `demonunited.com`; both domains + `shopId=7165935673` allowlisted*; first name required (`ShredDeals`)
- [ ] **Endura**: https://www.endurasport.com (mtb) — `/pages/sign-up`
- [ ] **EVOC**: https://evocsports.us (mtb, ski) — email-only form
- [ ] **Fasthouse**: https://www.fasthouse.com (mtb) — email-only form
- [ ] **G-Form**: https://www.g-form.com (bmx, mtb, skate) — email-only embed
- [ ] **Haro**: https://www.harobikes.com (bmx) — footer email form (phone optional)
- [ ] **Kali**: https://www.kaliprotectives.com (bmx, mtb) — email-only form (`shopId=17288637` pinned)
- [ ] **Kink**: https://www.kinkbmx.com (bmx) — email-only form (`shopId=2786459757` pinned)
- [ ] **Race Face**: https://www.raceface.com (mtb) — email-only form
- [ ] **Shredly**: https://shredly.com (mtb) — email-only embed
- [ ] **Smith**: https://www.smithoptics.com (mtb, ski) — email-only form on `/en-us`
- [ ] **Triple 8**: https://www.triple8.com (bmx, skate, ski) — "Email Only" embed
- [ ] **Troy Lee Designs**: https://www.troyleedesigns.com (bmx, mtb) — email + subscription checkbox list

Not listed: stores currently disabled in scrapers (`Skate Deluxe`, `Muir Skate`).
