# Is everything on sale on the site?

Checked 2027-01-01 by `sale_completeness.py` (`sale-completeness.yml`). For each Shopify store we read: every marked-down item in its catalog, against what we list. **Missed** means our own rules accept the item and two checks in a row found it unlisted. Observation only.

## Needs a look

Nothing: no store has 15 or more missed items that are also 10% of what our rules accept.

## Every store

"Not listed now" includes items marked down since the last scrape. "No rule" is what no sport of ours accepts, often on purpose (road bikes, moto, clothing under 20% off). A plus: the store stopped answering part way.

| Store | On sale | Our rules accept | Not listed now | Missed | No rule: mostly |
|---|---:|---:|---:|---:|---|
| Cambria | 3805 | 1563 | 850 | first check | MTB Short Sleeve (237), MTB Shorts (208), MTB Long Sleeve (143), Helmet Parts (103) |
| Aspen Ski and Board | 1143 | 1070 | 595 | first check | Gloves (24), Mittens (15), Cross Country Skis (5), Lifestyle Gloves (4) |
| Colorado Cyclist | 3241+ | 1672 | 347 | first check | Tires (452), Road Short Sleeve (89), Shoes - MTB (89), Helmet Parts (74) |
| Skipro | 2892 | 2094 | 330 | first check | Jackets (174), Pants & Bibs (165), Swim One Piece Suits (53), Gloves & Mittens (44) |
| Alpinestars | 1342 | 281 | 249 | first check | Jerseys (240), Hats (119), Pants (113), Tees (95) |
| Fasthouse | 365 | 244 | 229 | first check | Gloves (45), Goggle Lenses (15), Jerseys (13), Stickers (9) |
| evo | 8430 | 2715 | 135 | first check | Snowboard & Binding Packages (1651), Snowboard, Binding & Boot Packages (758), Ski & Binding Packages (259), Button-Downs (171) |
| Bike Mart | 2701 | 1525 | 98 | first check | Cycling Socks (193), Tires (77), Hubs (74), Stems (74) |
| 7mesh | 249 | 227 | 64 | first check | Unisex (6), Apparel (6), Women (5), (no type) (2) |
| Willis Ski and Board | 861 | 765 | 46 | first check | Womens Sportswear (25), Mens Sportwear (15), Kids Gloves and Mittens (7), Accessories (6) |
| Endura | 121 | 21 | 21 | first check | Jacket (40), Tops (14), Trousers or Pants (12), Midlayer (6) |
| Dakine | 185 | 22 | 17 | first check | Laptop Backpack (45), Lifestyle Backpack (31), Waist Travel Pack (16), Crossbody Bag (14) |
| Troy Lee Designs | 37 | 18 | 17 | first check | ACCESSORIES (19) |
| Worldwide Cyclery | 47 | 37 | 13 | first check | T-Shirt (7), Sweatshirt/Hoodie (1), Jackets (1) |
| Mike's Bikes | 626 | 344 | 11 | first check | COMPONENTS/SADDLES/ROAD SADDLES (13), BIKES AND FRAMES/BIKES - ELECTRIC/ELECTRIC ROAD/SKITCH (9), APPAREL/SHOES/ROAD SHOES (8), BIKES AND FRAMES/BIKES - GRAVEL/GRAVEL/ASPERO (8) |
| Zeitbike | 85 | 37 | 11 | first check | Wheels (17), Accessories (5), Bicycles - E-Bikes (4), Stands (4) |
| Triple 8 | 32 | 21 | 10 | first check | Helmets (8), (no type) (3) |
| Gear West | 1029 | 500 | 9 | first check | Neutral (67), Race (38), ALPINE - SNOWBOARD - Boards (29), Baselayers (26) |
| Smith | 68 | 38 | 9 | first check | Sunglass (26), Combined Listing (3), Accessory (1) |
| The Path | 425 | 39 | 7 | first check | Tires (92), Apparel (72), Components (41), Chainrings (13) |
| Race Face | 82 | 76 | 6 | first check | Accessories (4), Spokes (2) |
| Bicycle Warehouse | 400+ | 242 | 4 | first check | Bikes - E-Hybrid (30), Jerseys (22), Gloves (15), Bikes - Hybrid (10) |
| Bikes Online | 490 | 210 | 4 | first check | Parts (122), Bikes (85), Accessories (36), Clothing & Protective Gear (34) |
| Haro | 48 | 28 | 4 | first check | Shirts (13), Sweatshirts (3), Jackets (2), Hoodies (1) |
| SPoT | 281 | 214 | 4 | first check | Shoes (40), Socks (10), Sticker (7), Pants (3) |
| Exodus | 558 | 427 | 2 | first check | Skate Shoes (38), Jeans (16), Kids Shoes (12), Snowboard Helmets (9) |
| G-Form | 44 | 21 | 2 | first check | (no type) (23) |
| Kinetic | 242 | 143 | 2 | first check | Footwear (32), Snowboards (23), Apparel (11), Bindings (6) |
| Utah Ski | 493 | 381 | 2 | first check | A G M (16), A G W (12), A M W (9), A M M (9) |
| Circuit BMX | 7 | 6 | 1 | first check | BIKE (1) |
| Fanatik | 576 | 463 | 1 | first check | Bottom Brackets (15), Decals (11), Jerseys (10), E-Bikes (9) |
| Kink | 13 | 9 | 1 | first check | T-Shirts (3), Specialty (1) |
| NHS | 334 | 292 | 1 | first check | General Accessories (20), Apparel Accessory (10), Truck Accessories (4), Trucks (2) |
| Powers BMX | 223 | 203 | 1 | first check | number plate (4), Other Stuff (2), Hubs (2), Race Pants (2) |
| The Lost Co. | 574 | 537 | 1 | first check | Bearings (20), Binders - Bolt-on (5), Number Plates (3), Tubeless Flat Fixers (2) |
| The Pro Ski and Ride | 336 | 255 | 1 | first check | Accessory (46), Clothing (9), Gloves & Mittens (9), Gear Bag (7) |
| 187 Killer Pads | 5 | 5 | 0 | first check |  |
| 45NRTH | 9 | 2 | 0 | first check | (no type) (7) |
| 7iDP | 21 | 12 | 0 | first check | (no type) (4), Open Face (3), P23 V2 Helmet (2) |
| Albe's BMX | 173 | 161 | 0 | first check | OTHER SHIT (5), CLOTHING & SHOES (3), (no type) (1), BMX BIKES (1) |
| Bern | 3 | 3 | 0 | first check |  |
| Demon | 41 | 23 | 0 | first check | Apparel (5), SKI/SNOW (4), Accessories (3), Bundle (3) |
| EVOC | 38 | 17 | 0 | first check | Seat Bags (7), Luggage / Duffle Bags (4), Handlebar Bags (4), Snow Gear Bags (2) |
| Empire BMX | 0 | 0 | 0 | first check |  |
| Full Factory | 38 | 30 | 0 | first check | Long Sleeves (4), T-Shirts (3), Face Masks (1) |
| Kali | 14 | 3 | 0 | first check | Moto-Parts (2), Bike - Youth - ChakraChild (1), Bike - Urban - Cruz (1), Bike - Road (1) |
| Meseroll | 42 | 26 | 0 | first check | Pants (4), Shirts (3), Hoodies (3), Shorts (2) |
| Shredly | 161 | 124 | 0 | first check | Trail Romper (7), BT 3/4 (5), Mountain Bike Gear Bag (3), Biker Cham (3) |
| Source BMX US | 392 | 298 | 0 | first check | T-shirts (12), Race Tops (12), Accessories (7), Shoes (7) |
| Sparky's Brands | 0 | 0 | 0 | first check |  |
| TGM | 1014+ | 506 | 0 | first check | Disc (193), Shirts (65), Hoodies and Sweatshirts (54), Mens Shoes (49) |

Could not be read this time: Stash Cycles.

Not covered: stores that aren't on Shopify or have no product feed (Tactics, Zumiez, CCS, Skate Warehouse, Christy Sports, Peter Glenn, Ski Essentials, Jenson USA and others).
