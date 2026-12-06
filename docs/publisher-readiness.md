# ShredDeals publisher readiness

Baseline reviewed November 23, 2026 from the live site and repository at `65bc07f`. The publisher changes in this branch still need review and production verification.

## What the audit found

| Area | Baseline | Change or follow-up |
| --- | --- | --- |
| Publisher information | No dedicated About, Methodology, Contact, Privacy, Terms, or Affiliate Disclosure pages found in the live shell or source. The catalog Insights panel already has original price-change and retailer activity analysis. | Published static `/about/`, `/how-it-works/`, `/guides/`, `/contact/` (`alerts@shreddeals.com`), `/privacy/`, `/terms/`, and `/affiliate-disclosure/` pages, linked from the existing My stuff panel and a compact footer on every publisher page. Policy copy uses the reviewed text in [policy drafts](publisher/policy-drafts.md). |
| Canonical domain | HTTP apex and HTTPS www both resolved to the HTTPS apex. The root and Skate catalog had titles, but no canonical, description, or JSON-LD. | Added root and publisher-page canonical URLs, distinct titles and descriptions, and Open Graph text and URLs. Added `WebSite` JSON-LD on the homepage only. |
| Crawler entry points | No checked-in sitemap or robots file. The live sitemap returned 404; requests for robots and a nonsense URL produced error responses, including upstream 503s, from this environment. The existing generic error documents were not useful publisher navigation. | Added `sitemap.xml` with eight stable URLs (home plus the seven publisher pages), `robots.txt` advertising it, and a custom noindex `404.html`. Confirm the production host serves `404.html` with HTTP 404 after release. |
| Catalog and indexing | The root shell loads sport HTML in an iframe. Interactive facets, search, and Quick View depend on JS. Quick View is a modal in the catalog, with no independently served product landing page. Explore Dirt Jump is explicitly a noindex demo. | Publisher pages are readable without JS. Query states stay shareable and the sitemap stays limited to stable pages. Product/Offer schema and rendering the catalog outside its frame remain parked until the owner asks. |
| Merchant links | Sampled 1,546 product and card retailer anchors in the live Skate HTML, spanning 14 hosts. The sampled links went to retailer domains, used `noopener`, and the only observed query keys were `variant` and `color`. No commission-related score input, affiliate configuration, or merchant click instrumentation was identified in the inspected catalog link code. | Preserve the links. Affiliate link rewriting, `rel="sponsored"`, and a visible label near paid links come later (from Claude) only after AvantLink and merchant approval. |
| Accessibility and performance | Existing PR workflow has mobile and desktop browser checks, including catalog readiness and navigation. | Publisher pages are plain static HTML + shared `publisher.css` with no JS, external fonts, or new analytics, checked at 390 px and 1280 px with zero sideways scroll. |

## Editorial workflow

The Guides index links to How it works and all five sport catalogs plus Top deals. Two initial editorial drafts remain in `docs/` (excluded from Pages) for owner review before publishing:

1. [How to tell whether a skateboard deck is a good deal](publisher/deck-deal-guide.md)
2. [What a price drop and a lowest observed price actually tell you](publisher/price-drop-guide.md)

For an approved article, copy the page structure and stylesheet from `guides/index.html`, give it a stable URL and unique description, and include the author or publisher, publication date, sources, and visible links back to Guides and the relevant catalog. Add accurate Article metadata and a breadcrumb only when the page displays that information. Add the approved page to Guides and update `sitemap.xml` in the same PR. Keep unapproved copy in `docs/`. RSS can wait until there is a publication cadence.

Useful next landing pages would be Skateboard deck deals (fit, reference price and deck-only comparisons), BMX bike deals (complete vs parts, fit and shipping), MTB component deals (standards and variant compatibility), ski deals (lengths, bindings and seasonal timing), and snowboard deals. Each needs useful static text and a link to the corresponding live catalog. Start with decks, and avoid pages generated from every filter combination.

Ideas for later articles include deck width and wheelbase (measure your current deck, compare published specs, account for missing dimensions), BMX discounts (verify axle and driver compatibility, shipping and comparison prices), and MTB offers (confirm interface standards and compare like variants). Develop these only when there is evidence or a practical comparison to show. Link new guides from relevant pages and share useful analysis manually with relevant communities where their rules allow.

## Audience measurement

Cloudflare Web Analytics is already embedded in generated catalogs via `page.py` and observed on the live Skate catalog. The shell has no beacon, and CI removes it. A catalog iframe load may show up as a catalog visit or sport transition. It should not be assumed to represent a new person, and a filter change is not necessarily a separate view. The owner should verify actual measurements and referrer attribution in the Cloudflare dashboard against a clean visit, a sport switch, a direct report visit, and internal navigation. [Cloudflare Web Analytics](https://developers.cloudflare.com/web-analytics/about/)

Keep Cloudflare and Search Console as the initial measurement tools. Use page visits and known referrers from Cloudflare, and Google impressions and clicks from Search Console. Until event collection is reviewed and configured, record category-filter usage, returning visitors, outbound clicks, and search usage as unmeasured. For confirmed email alerts, use an existing aggregate only if it is safe and available. Do not export addresses or tokens. If the owner later approves event measurement, retain only coarse sport or category, action names, retailer domain, and aggregated counts. Keep search text, full merchant URLs, email addresses, and persistent identifiers out of events. Respect applicable consent and opt-out choices.

| Monthly measure | Source |
| --- | --- |
| Visits, traffic sources and most visited pages | Cloudflare, after checking iframe attribution. Use the provider’s metric labels and mark deduplicated visitors unavailable if unmeasured. |
| Google organic impressions and clicks, leading queries and pages | Search Console Performance, using the same date range each month. |
| Merchant clicks, search, category and alert engagement | Report measured aggregates, otherwise record as unmeasured. |
| Approved content published and meaningful referrals or backlinks | Publication log, known referrers, and Search Console Links. |

## Search Console setup

1. Add a **Domain** property for `shreddeals.com` in Google Search Console under the Google account that owns the site. Add the provided TXT record in Cloudflare DNS and verify ownership. Keep the TXT record active. [Domain verification](https://support.google.com/webmasters/answer/34592)
2. After merging, verify HTTP and `www` still redirect to `https://shreddeals.com/`, confirm HTTP 200 on `robots.txt`, `sitemap.xml`, and all seven publisher pages, and confirm an invalid URL returns HTTP 404 with `404.html`.
3. Under **Sitemaps**, submit `https://shreddeals.com/sitemap.xml` and confirm Search Console reads all eight canonical URLs without errors. [Sitemaps report](https://support.google.com/webmasters/answer/7451001)
4. Run **URL Inspection** on `https://shreddeals.com/` and one publisher page (for example `https://shreddeals.com/about/`) to confirm live rendering and the declared canonical. Check Pages and Performance monthly.

## Publisher profile draft

ShredDeals is an action-sports deal discovery site at `shreddeals.com` for shoppers comparing skateboarding, ski, snowboard, mountain bike, and BMX gear, plus a cross-sport Top deals view. It aggregates marked-down sale listings across retailers and connects current offers to observations of price changes and tracked lows. Visitors can filter by sport, product type, retailer and available specs, group likely matches across retailers, and use Quick View, saved views, and browser favorites. Coverage changes with the catalogs. There is no claim of a retailer partnership or hands-on gear testing.

Current public discovery surfaces include the five sport catalogs, Top deals, original analysis in Insights, and the static publisher pages (`/about/`, `/how-it-works/`, `/guides/`, `/contact/`, `/privacy/`, `/terms/`, `/affiliate-disclosure/`). Public contact is `alerts@shreddeals.com`. Future monetization may include clearly disclosed commissions on qualifying retailer purchases, subject to approval and merchant terms; commissions never affect what is listed or how deals are ranked.

### AvantLink readiness checklist

- [x] Public HTTPS domain and working five-sport + Top deals discovery.
- [x] Original tracked-price and retailer activity analysis in the product.
- [x] Confirm public publisher contact (`alerts@shreddeals.com`) and publish About, How it works, Guides, and Contact pages.
- [x] Review and publish Privacy policy (`/privacy/`), Terms of use (`/terms/`), and Affiliate disclosure (`/affiliate-disclosure/`).
- [x] Add canonical metadata, `WebSite` JSON-LD on the homepage, `sitemap.xml`, `robots.txt`, and noindex `404.html`.
- [ ] Review and publish the two editorial guides (`docs/publisher/deck-deal-guide.md`, `docs/publisher/price-drop-guide.md`) when ready.
- [ ] Verify Search Console domain ownership, submit `https://shreddeals.com/sitemap.xml`, and run URL Inspection.
- [ ] Submit the AvantLink application; after approval, verify merchant program terms and content permissions before enabling labeled `rel="sponsored"` affiliate links. [AvantLink application guidance](https://support.avantlink.com/hc/en-us/articles/203095229-How-to-Become-an-AvantLink-Affiliate) · [Application FAQ](https://support.avantlink.com/hc/en-us/articles/204952129-Affiliate-Application-FAQ) · [Ownership verification](https://support.avantlink.com/hc/en-us/articles/360052486452-Affiliate-Application-Traditional-Affiliate-Website-Ownership-Authentication-Instructions)
