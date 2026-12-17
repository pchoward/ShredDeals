# First-Party Product Detail Flow — Architecture & Rollout Plan (Issue #219)

**Status:** Phase A design & Phase B incremental implementation (ShredDeals 1.1)  
**Issue:** [#219](https://github.com/pchoward/ShredDeals/issues/219)

## 1. Current-State & Historical Audit

- **Current card interaction (`page.py`, `page.js`):** Each deal card renders a stretched `<a class="card-store-link" target="_blank" rel="noopener">` covering the card surface so clicking the photo or title exits directly to the retailer. A separate `.card-quick` button opens `#quickView` (`openQuickView(card, pinned, forceSheet)`).
- **`openProduct(id)` in `page.js:6420`:** Already exists as a thin wrapper that resolves `dealNode(id)` and calls `openQuickView(card, true, !!fromGroup)` rather than rendering a dedicated full-page product view.
- **Git history check:** Across the 602-commit repository history, desktop Quick View was added in PR #444 (`55da15d` / `cf79092`), color swatches in `cf10283`, and split catalog JSON in Track 8 (`0fcccb5`). No separate static product-detail HTML generator previously existed; the larger detail experience remembered from earlier iterations corresponds to the expanded mobile/desktop Quick View sheet and the parked V3.2 prototype (`#198`).
- **Identifier stability finding:** `page.py:2330` assigns `record["id"] = str(index)`, which renumbers whenever listings enter or leave a daily scrape. By contrast, normalized canonical product URL (`item.url`, used as the key in `history.json`, `technical.json`, and `localStorage["salesscraper2.stars"]`) is stable across scrapes and survives after a listing sells out or drops off sale.

## 2. Flow Comparison

| Dimension | Today's Quick View (`#quickView`) | The Dropper Detail Page | Proposed ShredDeals First-Party Detail (`#productDetail`) |
|---|---|---|---|
| **Role** | Fast in-place preview while scanning a grid | Dedicated full-page listing view | Dedicated full-page listing view; **Quick View preserved** for rapid preview |
| **Static GitHub Pages cost** | 0 extra files | Server-rendered `/deals/:id` | **0 extra HTML files** — shell route `/?sport=<sport>&view=deal&u=<canonical_url>` |
| **Payload & 1.0 perf** | Uses already-loaded iframe catalog | Full page request | Reuses existing split `catalog.json`, `history.json`, `technical.json`, `top-deals.json` lazily for the single requested sport only |
| **Bookmark & new-tab longevity** | Transient modal only | Database ID | Stable canonical URL; expired/removed deals fall back gracefully to `history.json` instead of dead-ending |
| **Back / Forward UX** | Closes modal | Browser navigation | `pushState` into `#productDetail` while keeping `#skateFrame` / `#globalSearch` mounted → instant Back with preserved filters, query, and scroll |
| **Variant / size display** | Compact chip list | Long multi-row variant tables | Compact clickable chips using store `size_label`, showing variant price deltas and direct `?variant=` links without fabricating stock |

## 3. Routing, Data & Identity Contract

1. **URL format:** `/?sport=<sport>&view=deal&u=<encoded_canonical_url>` (optional `&vid=<variant_id>` when coming from a filtered variant).
2. **Data resolution (lazy, per-sport cached):**
   - Resolves the sport's base catalog path from `sportConfig` (`sale_items_chart.html`, `mtb/sale_items_chart.html`, etc.).
   - Lazily fetches sibling `catalog.json`, `history.json`, and `technical.json` in parallel (shared cache with Global Search Quick View — zero duplicate downloads) plus `navigation/top-deals.json` for active store promos.
   - Matches active listing by canonical `item.url` in `catalog.json`.
   - If the listing is no longer active in `catalog.json`, checks `history.json[u]` and renders a clear **unavailable / no longer on sale** state with tracked historical prices, retailer verification link, and one-click recovery into active deals or search.
3. **Never fabricate data:**
   - Variant sizes/prices come strictly from `technical.json` `offers` (live `available !== false` offers with `size_label`/`vid`) or Skate `catalog.json` `shoesize`/`shoeprices`.
   - Cross-store comparisons come strictly from `catalog.json` `offers` (existing conservative matcher in `matching.py`).
   - Related deals use strict same-sport + same-category + same-brand matching (excluding self, capped at 6 in-stock items).
4. **Shared state & accessibility:**
   - Watch/Star uses `localStorage["salesscraper2.stars"]` identically to sport catalogs and Global Search.
   - Keyboard-navigable controls, visible focus states, proper `<main>` heading hierarchy, and zero horizontal overflow at `1440px`, `390px`, and `320px`.

## 4. Phased Implementation Plan

- **PR A (`feat/product-detail-view`):** Add this design document, implement the `#productDetail` shell route and full renderer (gallery + color swatches, pricing + deal score breakdown, full interactive SVG price-history chart with hover/tap readout, specs, in-stock variant size chips with `?variant=` links, cross-store offers, active store promo copy, Watch toggle, related deals, unavailable-deal fallback, `← Back to deals`), wire `Full details →` entry points from Quick View (Global Search + Sport Catalogs) and `shreddeals:open-deal` postMessage bridge, and add full Playwright + unit regression coverage.
- **PR B (`feat/product-detail-card-flow`):** Update card surface clicks (image & title) to navigate to `#productDetail` (with standard `<a>` semantics for Cmd/Ctrl-click new-tab), keep Quick View as the rapid preview control, expose an explicit `View at <Store> ↗` retailer button on every card (preserving active `?variant=` URLs), and update card-click regression assertions in lockstep.
