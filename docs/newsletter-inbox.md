# Store newsletters in the promo strip

Owner, 2026-11-27. Some stores we can't scrape (Jenson USA, Dan's Comp and
Competitive Cyclist all have bot walls) email their sales and codes. Their mail
goes to a ShredDeals inbox. The promo strip then shows those codes and links
to the store's homepage. Their items aren't listed.

## How it works
1. **Cloudflare Email Routing** sends mail for `NEWSLETTER_INBOX` (e.g.
   `deals@shreddeals.com`) to the alerts Worker's `email` handler
   (`worker/src/newsletters.js`).
2. **The Worker keeps a mail only when all of these hold:**
   - it's addressed to that inbox;
   - its From domain belongs to a store in `SENDERS`;
   - Cloudflare's own Authentication-Results says **DMARC passed** for that domain.

   So forged or unrelated mail is dropped. The store name comes from
   `SENDERS`, never from the mail. Only the subject and up to 20,000
   characters of text are kept, for 45 days.
3. **The promo check** (`promo-check.yml`, twice a day) gets the stored
   mail through a separate `newsletters` job. That job holds the alerts secret,
   makes the signed `GET /v1/internal/newsletters` and reads no store pages.
   The promo job, which reads untrusted store pages, gets the mail as a file
   and holds no secret. It finds codes with the
   same rules it uses on store pages (`promos.newsletter_promos`). Sign-up,
   text-club and first-order codes are left out, judged by the code's own
   sentence and the one before it. A code shows until its end date; with no
   end date, for 7 days after the mail; "ends tonight" means the day it was
   sent.

Mail text is untrusted data. Only the code, the discount, the end date and
conditions ("sale items", "full price") are taken from it, each checked
against a strict pattern.

## Setup (owner)
1. **Cloudflare Email Routing** (done 2026-11-28): enabled on shreddeals.com.
   The old Resend receiving MX record was removed, since nothing used it;
   Resend's sending records are unchanged. A catch-all forwards every other
   address (alerts@ included) to the owner's inbox.
2. **Routing rule:** `deals@shreddeals.com` first goes to **Send to an
   email** (the owner's inbox), for the newsletter sign-ups and their
   confirmation links. Then switch it to **Send to a Worker** →
   `skatedeals-alerts`.
3. **Worker secret:** Cloudflare → Workers & Pages → `skatedeals-alerts` →
   Settings → Variables and Secrets → add secret `HMAC_SECRET` (32+ random
   characters). Save the same value as the GitHub secret `ALERTS_HMAC_SECRET`.
4. **Deploy** with the **"Alerts - Deploy Worker"** workflow (see
   `docs/alerts-backend.md`). It writes `NEWSLETTER_INBOX` (default
   `deals@shreddeals.com`), applies the `newsletters` migration and deploys.
5. **GitHub variables:** `NEWSLETTERS_ENABLED` = `1`, and `ALERTS_API_URL`
   = the Worker URL.
6. **Sign `deals@shreddeals.com` up** for the newsletters of Jenson USA, Dan's
   Comp, Competitive Cyclist and Universal Cycles (weekly Special Sheet, 2026-11-29), 45NRTH (2026-11-29) and Skate
   Warehouse (owner, 2026-12-10). These are owner-approved subscriptions only
   (CLAUDE.md).

## Wave D capture (D-C1, 2026-12-13)
- **Picture banners:** besides the plain-text part, the Worker keeps the HTML
  part's image alt text and Shopify `/discount/CODE` links. When the plain
  part is only a stub ("View in browser"), the whole HTML text is kept.
- **Dropped mail is counted:** mail from a domain not in `SENDERS`, mail
  failing DMARC and oversized mail are counted in D1 `newsletter_drops`
  (migration `0005`): day, sender domain, reason, count and an 80-character
  subject, kept 30 days. The signed list returns them, and the newsletter job
  logs one line each: `Newsletter drop: <domain> <reason> xN, last '<subject>'`.
  A store mailing from a new domain shows up there; add it to `SENDERS`.
- **Sign-up confirmations are forwarded:** set the repository variable
  `WORKER_CONFIRM_FORWARD_TO` to the owner's address (it must be a verified
  destination in Email Routing → Destination addresses) and redeploy. A
  "confirm your subscription" mail from a known store (DMARC passed) is then
  forwarded there and also stored. So `deals@` can stay on the Worker; it no
  longer has to be routed to Gmail for sign-ups. Unknown or unauthenticated
  senders are never forwarded. A new store's confirmation is only forwarded
  once its domain is in `SENDERS`.

## Adding a store
Add its sending domain to `SENDERS` in `worker/src/newsletters.js` (redeploy),
and its name, homepage and sports to `NEWSLETTER_STORES` in `promos.py`, with
the owner's OK for the subscription.

## Checking it
The promo check's log says "Newsletters: N mails, M current offers". The
store monitor lists new email offers on the "Store monitor" issue for the
first weeks, so wrong matches can be tuned.

## "Didn't work" reports (2026-12-02)
- **From the page:** the promo strip's "Didn't work?" button (Codex task 33) posts `{store, code}` to the Worker's `POST /v1/promo-report`. Only shreddeals.com may post, with a limit of 20 reports a day per visitor. The visitor is kept as an HMAC of the IP, never the IP.
- **In the promo check:** the newsletter job also reads the signed `GET /v1/internal/promo-reports` and hands the counts to the promo job. A code reported in the last 60 days isn't listed, and the Actions log names each one ("reported as not working").
- **Deploy:** needs migration `0003_promo_reports.sql`. Run "Alerts - Deploy Worker" with dry run off.

