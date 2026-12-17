# Footwear data contract (ShredDeals 1.1)

For Antigravity and anyone building on shoe data. Owner brief 2026-12-17:
Claude owns extraction, classification and the data; Antigravity owns how
it is shown. Rules: `sports/footwear.py`. Tests: `test_footwear.py`.

## Where shoes live

| Sport | Stored category (`part`) | Menu heading | Status |
|---|---|---|---|
| Skate | `Sneakers` | Sneakers | unchanged (page.py / page.js shoe-size filter) |
| BMX | `Sneakers` | **Shoes** | live (#566), from the BMX scrape |
| MTB | `Sneakers` | **Shoes** | its own `mtb-footwear` section (`catalogs/mtb/footwear`), scraped in the apparel run |

Stored data keeps `Sneakers` everywhere, so price history, alerts and old
links don't change. `sports/headings.py` renames it to Shoes on BMX and MTB;
`?type=sneakers` opens Shoes (`ALIASES`).

## Fields on a shoe listing (BMX, MTB)

Same shape as every other BMX/MTB listing (`sports/offers.py`):

```
item.technical_offers = [{
  "variant_id": 4254...,            # the buyable variant (page link: ?variant=)
  "price": 65.0, "compare": 95.0,   # this variant's own sale and regular price
  "available": true,                # true / null (unknown); sold-out variants are never offers
  "size_label": "10",               # the store's own size text, unchanged
  "specs": {
    "shoe_size": ["US 10"],         # only when the store says this variant is in stock
    "apparel_gender": ["Men's"],    # Men's / Women's / Youth / Unisex, only when stated
    "color": ["Black/Gum"],         # the variant's colour option
    "pedal_type": ["Flat"]          # MTB only: "Flat" or "Clipless (MTB)", only when stated
  }}, ...]
item.technical_specs = union of the offers' specs
```

* Full-price sizes are not offers: a size filter can only match a size that
  is in stock **and** marked down, at that size's own price.
* `shoe_size` values keep the store's system and are never converted:
  `US 9.5` (US men's / unisex), `US W 8`, `US Youth 5`, `EU 42`, `UK 8`. A
  store that states two ("45/10.5", "M 9 / W 10.5") gives both values.
* `item.price_new` / `price_old` stay the cheapest in-stock sale variant, as
  for every listing.

## Sidebar fields (already rendered by the shared sidebar, `sports/facets.py`)

| Key | Label | URL param | Headings |
|---|---|---|---|
| `shoe_size` | Shoe size | `bmx_shoesize`, `mtb_shoesize` | Shoes |
| `apparel_gender` | Gender | `bmx_gender`, `mtb_gender` | Shoes plus the existing ones |
| `color` | Color | `bmx_color` | every BMX heading |
| `pedal_type` | Pedal type | `mtb_pedal` | Pedals and Shoes (MTB) |

No page.js change is needed for these to work. Global search
(`search_index.py`) lists the catalog's `shoesize` (US men's numbers) for
rows under `Sneakers` or `Shoes`. Requests for Antigravity
(not blocking):

1. When a `shoe_size` filter is on, show the matching offer's price and
   link (the same as other technical filters already do).
2. Optionally show `size_label` in quick view so shoppers see the store's
   own wording.
3. The Skate-only "US men's" shoe-size section in `page.py` no longer
   appears on BMX (its rows are now under Shoes, not Sneakers). The BMX
   "Store size" label in `page.py` can be removed when convenient.
