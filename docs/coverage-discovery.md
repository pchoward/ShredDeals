# Coverage discovery

Written 2026-12-17 03:52 UTC by `coverage_discovery.py` from each sport's saved feed summary (skate 2026-12-16, bmx 2026-12-17, ski 2026-12-17, mtb 2026-12-17, snowboard 2026-12-16). Observation only: nothing here changes the site. Counts are marked-down, buyable products in the sale feeds the scrapes already read.

## Left-out product types

Marked-down products whose store type maps to no category on that sport.

| Store | Sport | Store's type | Marked down | Looks like | Confidence | Look at | Examples |
|---|---|---|---:|---|---|---|---|
| Skipro | ski, snowboard | Snowboard Bindings | 69 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Insulated Ski and Snowboard Pants | 47 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Gear West | ski | ALPINE - SNOWBOARD - Boards | 38 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Skipro | ski, snowboard | Gloves & Mittens | 34 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Snowboard Boots | 32 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Kinetic | skate, bmx | Snowboards | 31 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| TGM | skate, bmx | Womens Shoes | 29 | Shoes | high | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Shell Ski and Snowboard Pants | 27 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Bicycle Warehouse | mtb | Gloves | 26 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Gloves | 22 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Source BMX US | bmx | Shoes | 19 | Shoes | high | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Skipro | ski, snowboard | Rash Guard | 16 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Bicycle Warehouse | mtb | Shoes | 14 | Shoes | high | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Insulated Ski and Snowboard Jackets | 11 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Snowboard Mittens | 10 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Triple 8 | skate, bmx, ski | Helmets | 10 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Snowboard Helmets | 9 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Skipro | ski, snowboard | Water Ski Bindings | 9 | Ski | high | map the type to its category | (examples after the next scrape) |
| Mike's Bikes | mtb | APPAREL/SHOES/MOUNTAIN SHOES | 8 | Shoes | high | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Snowboard Jackets | 7 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Gear West | ski | Snowboards | 7 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| The Pro Ski and Ride | ski, snowboard | Gloves & Mittens | 7 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Gear West | ski | Running Shoes | 6 | Shoes | high | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Cross Country Skis | 5 | Ski | high | map the type to its category | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Cross Country Ski Boots | 5 | Ski | high | map the type to its category | (examples after the next scrape) |
| Bicycle Warehouse | mtb | Gloves and Liners | 5 | Protection | high | protection: map the type to Protection | (examples after the next scrape) |
| Demon | skate, bmx, ski, mtb | MTB/BMX | 5 | BMX | high | another sport's stock: consider reading this store for BMX | (examples after the next scrape) |
| Demon | skate, bmx, ski, mtb | SKI/SNOW | 5 | Ski | high | another sport's stock: consider reading this store for Ski | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Snowboard Pants | 5 | Snowboard | high | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Skipro | ski, snowboard | Water Skis | 5 | Ski | high | map the type to its category | (examples after the next scrape) |
| Willis Ski and Board | ski, snowboard | After Ski | 5 | Ski | high | map the type to its category | (examples after the next scrape) |
| Albe's BMX | bmx | CLOTHING & SHOES | 4 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Lifestyle Gloves | 4 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Bicycle Warehouse | mtb | Shoe Covers | 4 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | Shoes | 4 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | Gloves & Mittens | 4 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Gear West | ski | Gloves | 4 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Kinetic | skate, bmx | Snowboard Boots | 4 | Snowboard | medium | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Skipro | ski, snowboard | Winter Shoes | 4 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| 7iDP | bmx, mtb | Open Face | 3 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Goggles | 3 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Longboard Wheels | 3 | Skate | medium | map the type to its category | (examples after the next scrape) |
| Fanatik | mtb | Bike Racks/Tailgate Pads | 3 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Gear West | ski | Men's Shoes | 3 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | Offroad Cycling Shoes | 3 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | Triathlon Shoes | 3 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | Nordic Ski Pants & Tights | 3 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Mike's Bikes | mtb | APPAREL/SHOE COVERS/SHOE COVERS | 3 | Shoes | medium | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Ski Essentials | ski | Nordic > Ski > Classic > Flat | 3 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Ski Essentials | ski | Nordic > Ski > Classic > Package | 3 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Ski Essentials | ski | Alpine Ski > Sock > Over The Calf | 3 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Skipro | ski, snowboard | Water Ski Gloves | 3 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Source BMX US | bmx | BMX Rear Hub Guards | 3 | BMX | medium | map the type to its category | (examples after the next scrape) |
| The Pro Ski and Ride | ski, snowboard | Shot Skis | 3 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Willis Ski and Board | ski, snowboard | Mens Gloves | 3 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Willis Ski and Board | ski, snowboard | Womens Gloves | 3 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Shell Ski and Snowboard Jackets | 2 | Snowboard | medium | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Stomp Pads | 2 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| EVOC | ski, mtb | Full Finger Gloves | 2 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Longboard Trucks | 2 | Skate | medium | map the type to its category | (examples after the next scrape) |
| Gear West | ski | Ski Packages | 2 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Gear West | ski | ALPINE - SNOWBOARD - Bindings | 2 | Snowboard | medium | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Gear West | ski | ALPINE - SNOWBOARD - Accessories | 2 | Snowboard | medium | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Kinetic | skate, bmx | gloves | 2 | Protection | medium | protection: map the type to Protection | (examples after the next scrape) |
| Meseroll | bmx | Skate | 2 | Skate | medium | another sport's stock: consider reading this store for Skate | (examples after the next scrape) |
| Skipro | ski, snowboard | Snowboard Accessories | 2 | Snowboard | medium | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Skipro | ski, snowboard | Ski Bags | 2 | Ski | medium | map the type to its category | (examples after the next scrape) |
| Aspen Ski and Board | ski, snowboard | Ski Straps | 1 | Ski | low | map the type to its category | (examples after the next scrape) |
| EVOC | ski, mtb | Tailgate Pads | 1 | Protection | low | protection: map the type to Protection | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Snowboard Gloves | 1 | Snowboard | low | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Exodus | skate, bmx, snowboard | Snowboard Golves | 1 | Snowboard | low | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Fanatik | mtb | Shoes | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | NORDIC - XC SKIS - Skate Skis | 1 | Ski | low | map the type to its category | (examples after the next scrape) |
| Gear West | ski | NORDIC - XC SKI BOOTS - Skate | 1 | Ski | low | map the type to its category | (examples after the next scrape) |
| Gear West | ski | BIKE - BIKE ACCESSORIES - HELMETS - ADULT | 1 | Protection | low | protection: map the type to Protection | (examples after the next scrape) |
| Gear West | ski | ALPINE - SNOWBOARD - Boots | 1 | Snowboard | low | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Gear West | ski | Trail Shoes | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Gear West | ski | Snowboard | 1 | Snowboard | low | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Gear West | ski | Skateboards & Longboards | 1 | Skate | low | another sport's stock: consider reading this store for Skate | (examples after the next scrape) |
| Kinetic | skate, bmx | Shoes | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Kinetic | skate, bmx | Footwear Slip-on | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Kinetic | skate, bmx | Snowboard | 1 | Snowboard | low | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Kinetic | skate, bmx | Skateboards | 1 | Skate | low | map the type to its category | (examples after the next scrape) |
| Kinetic | skate, bmx | Footwear Low | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Mike's Bikes | mtb | APPAREL/SHOES/MOUNTAIN SHOES/UNION | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Mike's Bikes | mtb | APPAREL/SHOES/FOOTBEDS | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |
| Powers BMX | bmx | skateboard deck | 1 | Skate | low | another sport's stock: consider reading this store for Skate | (examples after the next scrape) |
| Ski Essentials | ski | Snowboard > Boot > Boa | 1 | Snowboard | low | another sport's stock: consider reading this store for Snowboard | (examples after the next scrape) |
| Ski Essentials | ski | Alpine Ski > Headwear > Winter Hat | 1 | Ski | low | map the type to its category | (examples after the next scrape) |
| Skipro | ski, snowboard | Rashguards | 1 | Protection | low | protection: map the type to Protection | (examples after the next scrape) |
| Skipro | ski, snowboard | Water Ski Ropes | 1 | Ski | low | map the type to its category | (examples after the next scrape) |
| Source BMX US | bmx | BMX Headset Spacers | 1 | BMX | low | map the type to its category | (examples after the next scrape) |
| TGM | skate, bmx | Shoe Accessories | 1 | Shoes | low | map the type to Sneakers; sports/footwear.py decides which are riding shoes | (examples after the next scrape) |

## Clothing no Apparel section reads

112 store types; the 15 largest. Apparel lists clothing 20% off or more (sports/apparel_stores.py); moto and other sports' lines stay out on purpose.

| Store | Sport | Store's type | Marked down | Examples |
|---|---|---|---:|---|
| Alpinestars | mtb | Jerseys | 168 | (examples after the next scrape) |
| Troy Lee Designs | bmx | JERSEYS | 87 | (examples after the next scrape) |
| Exodus | bmx | T-Shirts | 83 | (examples after the next scrape) |
| TGM | skate, bmx | Shirts | 70 | (examples after the next scrape) |
| Alpinestars | mtb | Shorts | 64 | (examples after the next scrape) |
| TGM | skate, bmx | Hoodies and Sweatshirts | 59 | (examples after the next scrape) |
| Kinetic | bmx | Apparel | 52 | (examples after the next scrape) |
| Alpinestars | mtb | Pants | 51 | (examples after the next scrape) |
| Exodus | bmx | Hoodies & Sweatshirts | 44 | (examples after the next scrape) |
| Troy Lee Designs | bmx | SHORTS | 43 | (examples after the next scrape) |
| Alpinestars | mtb | Jackets | 40 | (examples after the next scrape) |
| SPoT | bmx | T Shirt | 35 | (examples after the next scrape) |
| Gear West | ski | Jackets & Vests | 30 | (examples after the next scrape) |
| Gear West | ski | Baselayers | 28 | (examples after the next scrape) |
| SPoT | bmx | Pants | 28 | (examples after the next scrape) |

## Rules that left out markdowns

Reasons with 5 or more marked-down products, or examples 40% off or more. Expected exclusions (used, pre-order deposits, e-bikes, front shifting, rim brakes, shared-catalog copies) are not listed.

| Store | Sport | Reason | Products | Deep markdowns | Examples |
|---|---|---|---:|---|---|
| – | – | (examples after the next scrape) | – | – | – |

## Stores read on more than one sport

| Store | Marked down per sport |
|---|---|
| 187 Killer Pads | skate 11, bmx 11 |
| 7iDP | bmx 19, mtb 19 |
| Aspen Ski and Board | ski 609, snowboard 613 |
| Bern | ski 3, mtb 3 |
| Bikes Online | bmx 39, mtb 483 |
| Cambria | bmx 88, mtb 1253 |
| Colorado Cyclist | bmx 312, mtb 1308 |
| Demon | skate 42, bmx 42, ski 42, mtb 42 |
| EVOC | ski 44, mtb 44 |
| Exodus | skate 582, bmx 574, snowboard 584 |
| G-Form | skate 39, bmx 39, mtb 39 |
| Kali | bmx 15, mtb 15 |
| Kinetic | skate 271, bmx 270 |
| SPoT | skate 253, bmx 253 |
| Skipro | ski 1636, snowboard 1631 |
| Smith | ski 72, mtb 18 |
| TGM | skate 1093, bmx 1087 |
| The Pro Ski and Ride | ski 138, snowboard 137 |
| Triple 8 | skate 24, bmx 24, ski 24 |
| Troy Lee Designs | bmx 158, mtb 192 |
| Utah Ski | ski 541, snowboard 541 |
| Willis Ski and Board | ski 638, snowboard 638 |
| Zeitbike | skate 0, bmx 0, ski 0, mtb 48 |
| evo | skate 39, ski 857, mtb 504 |
