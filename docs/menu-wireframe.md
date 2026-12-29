# Menu wireframe

The map of every sport's menu: headings, the types inside each, and their
filters. **Change the wireframe first, then the code.**

- Live page (owner's view): https://claude.ai/artifact/8reCCQ41F9dnzBQAT8CX5A
- Copy in the repo: [`menu-wireframe.html`](menu-wireframe.html). Open it in a browser. Republish the artifact from it after editing.
- Code: `sports/headings.py` (`HEADINGS`, `GEAR`, `ALIASES`) and Skate's `PART_ORDER` in `page.py`.

## Rules (owner, 2026-11-07)

1. A heading is a thing to shop for. Types inside it (ski type, hub vs rim)
   are filters or chips, not more headings, so the menu stays short on a phone.
2. The gear at the bottom of every menu uses the same names on every sport, in
   this order: **Helmets · Goggles · Gloves · Protection · Backpacks**. Protection
   is pads, armor, impact shorts and wrist guards. Backpacks (owner, 2026-11-12;
   named 2026-11-26 the way the stores name it) is backpacks and hydration
   packs. MTB calls it **Packs & Hydration**, as bike shops do (Fanatik: "Packs &
   Hydration"; evo: "Hydration Packs & Bags"); Skate, Ski and BMX shops say
   "Backpacks". The store category stays Packs, and `?type=packs` links still
   open it. Its filters: **Type** (Backpack, Hydration pack, Hip pack, Protector pack,
   Avalanche airbag pack, Parts & refills: the stores' own words) and **Size
   (liters)** (Under 15L, 15–24L, 25–34L, 35L+). Each pack shows where it's used (owner,
   2026-11-14): ski, snowboard and avalanche packs on Ski; hydration, hip,
   lumbar and protector packs on MTB; a sport's own brands (Shadow for BMX,
   Spitfire for Skate) on that sport. Everyday packs are shared within two
   pairs: the skate and BMX shops' (Jansport, Vans, Herschel) on Skate and
   BMX, the ski and bike shops' (Arc'teryx, Topo, Dakine Campus) on Ski and
   MTB. A heading
   with no deals isn't shown.
3. Inside Protection, the **Protects** filter (knees, elbows, wrists, hips,
   back & chest) narrows on every sport.
4. Stored data keeps the stores' categories. The page groups deals into
   headings when it is built, so renaming a heading never makes deals look
   "gone" and then "new".
5. When a heading is renamed or merged, its old link slug goes in `ALIASES`, so
   saved links keep opening the right heading.
6. Parts stay in their heading as a **Type** (owner, 2026-11-26), the way
   Powers, Source and Circuit file spares (Hub Parts next to Hubs, Brake Parts
   next to Pads). On MTB every parts heading has a Type filter: the thing itself
   first (Forks, Hubs, Cranks), then its parts (Fork parts, Hub parts,
   Drivetrain parts). Rules: `sports/mtb/kinds.py`. Pedals keeps its own Pedal
   type filter instead. On BMX, the Type filter (formerly "Product kind") gains the spares the shops list
   separately (Fork parts, Crank parts, Headset parts, Stem parts, Pedal parts)
   and Brakes splits into Brakes, Brake kits, Levers, Cables, Pads and Brake
   parts (`sports/bmx/kinds.py`).
7. **Tools & Care** (owner, 2026-11-26) holds tools, pumps, bleed kits, lubes and
   cleaners from any heading, after the parts headings and before the gear, on
   MTB and BMX.
8. **Apparel** (owner, 2026-11-29) is the last heading on every sport: clothing
   at least 20% off the store's own price. MTB came first (bike shorts started
   it), then Ski, BMX and Skate the same day. Each sport keeps out the others'
   clothing: snow clothing only on Ski; road and gravel clothing on none. Its
   filters: **Type** (Shorts, Liner shorts, Bibs, Jerseys, Pants, Jackets,
   Vests, Tees, Hoodies, Shirts, Base layers, Socks, Hats), **Gender** and
   **Size**, counting only sizes still in stock. Gloves stay under Gloves, shoes
   and boots with gear, and other sports' clothing (moto, snow) stays out.
   Apparel has its own scrape (`catalogs/<sport>/apparel`), merged into the sport's
   page when it is built. Rules: `sports/apparel.py`; stores:
   `sports/apparel_stores.py`. Skate's Type/Gender/Size filters are built
   (task 31) in `page.py`/`page.js`, where Skate's sidebar lives.
   Skate's **Shoes** also holds Tactics' casual shoes, trail shoes, casual boots
   and slippers (owner, 2026-12-29), not its sandals. Its **Shoe type** filter
   (Skate Shoes, Casual Shoes, Trail Shoes, Casual Boots, Slippers) tells them
   apart; other stores' shoes there are all skate shoes.
9. **Snowboard** (owner, 2026-11-29) is the fifth sport: **Snowboards · Bindings ·
   Boots**, then the shared gear (Helmets · Goggles · Gloves · Protection ·
   Backpacks). Its filters follow Tactics' own: Snowboards: Size (cm), Width
   (Regular / Mid-Wide / Wide), Gender, Ride style, Ability level, Profile,
   Shape, Flex. Bindings: Binding size, Binding type (Strap / Step On / Rear
   Entry), Gender, Ride style, Flex. Boots: Boot size (US), Lacing (BOA / Dual
   BOA / Speed Lace / Traditional / Step On), Gender, Flex. Apparel comes last,
   as on every sport (jackets, pants, bibs; Tactics' snowboard clothing deals
   and the snow shops'). Rules and values:
   `sports/snowboard/`. Its own scrape: `scrape-snowboard.yml`.
10. **Top deals** (owner, 2026-12-05) is a tab **after BMX**: "Skate · Ski ·
   Snowboard · MTB · BMX · Top deals". Not first, and not a strip above the
   tabs (owner: those "would become the main view"). It shows the best deals
   across every sport in one grid. Each card is tagged with its sport and
   heading, with quick filters (All / Hot / All-time lows / Just dropped) and
   sport tick-boxes. Ranking and caps (3 per heading, 24 per sport, 60 shown)
   come from `top_deals.py`; the feed is `navigation/top-deals.json`.
11. **Shoes** (1.1, owner 2026-12-17) on BMX and MTB, before Apparel: riding
   shoes only (`sports/footwear.py`). Stored as `Sneakers`, Skate's category,
   so `?type=sneakers` opens Shoes. Filters: **Shoe size** in the store's own
   systems (US, US W, US Youth, EU, UK; never converted), **Gender** and
   **Color**; MTB adds **Pedal type** (Flat / Clipless (MTB)), only where the
   shoe states it. Skate keeps its Sneakers heading and filters.
12. **Dirt Jump** (1.1, owner 2026-12-24) sits right after All products on MTB
   and BMX. It isn't a heading: it opens the page's own filter over all
   products (Riding type on MTB, Discipline on BMX), and its deals stay under
   Bikes, Frames, Tires and so on too. Hidden when there are none. Entries:
   `landing_pages.FILTER_PAGES`; rules: `docs/dirt-jump.md`.
