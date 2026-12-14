# ShredDeals — Wave C Comprehensive Filter Audit & Maturity Report

**Audit date:** 2026-12-07
**Scope:** All five production catalogs (**18,042 active deals** across **Skate**, **BMX**, **MTB**, **Ski**, and **Snowboard**), 105 retailer feeds, all 55 sport × category combinations, facet/scraper code, raw `catalogs/*/previous_data.json` snapshots, and headless Chromium functional & latency testing at desktop (`1280×850`) and mobile (`390×844`).
**Status:** Permanent engineering reference. Update Section 8 (**Resolution Log**) as each Wave C finding is resolved, recording the PR number, regression tests, and verification results.

---

## 1. Executive Summary

ShredDeals already has an unusually strong foundation: multi-select variant-aware technical filtering (`SportSpecFilters`), dynamic cross-facet counts, URL deep-link restoration, zero-result guidance, clean cross-sport isolation, and strong mobile filter sheet ergonomics (`0` horizontal overflow across all five sports at `390px`). Comprehensive, visible filters — originally inspired by Tactics for Skate and Snowboard and expanded across every sport — remain a core differentiator.

However, the audit uncovered **systematic maturity gaps** across all five sports, including **6 Critical/High live defects** that silently break filtering, distort counts, degrade responsiveness, or overwhelm shoppers today:

1. **Snowboard `All products` dumps all 25 filter sections (`4,690 px` tall sidebar)** because `page.py:3029-3035` stamps `data-for` on Ski, BMX, and MTB but omits Snowboard (`0/18` `data-for` attributes).
2. **Ski chip counts are off by +1 on every Ski-only filter (`191` shown → `192` returned; `49` → `50`)** because `sports/apparel.py:38` misclassified `Armada ARV 84 Short Skis 2025` as `Apparel` (`Shorts`), leaving `catalogJson.part = "Skis"` while `technicalCatalog.part = "Apparel"` so it bypasses every Ski length/waist filter in `previews/sport-filters.js:100-104`.
3. **11 technical facets across Ski (8), Snowboard (1), MTB (1), and BMX (2) render in broken alphabetical order** (e.g., Ski waist `105–114 mm, 115 mm and wider, 85–94 mm, 95–104 mm, Under 85 mm`; Snowboard boot size `1, 10, 10.5 … 15, 2, 3 …`; MTB frame size `L, M, S, S1…S6, XL, XS, XXL`) due to raw string sorting in `sports/facets.py:67-70`.
4. **Three category filters are 100% dead in production:**
   - **BMX `Seat Style`** (`51/65 = 78%` populated in raw data!) is hidden (`0/0`) because `sports/bmx/facets.py:23` scopes it to `("Seating",)` instead of `("Seats & Posts",)`.
   - **Skate `Helmets` `Size`** renders an empty section (`Size(0)`) because `page.js:679` & `page.js:1280` hardcode `part: "Protection"`, skipping `part === "Helmets"`.
   - **Snowboard `Helmets`, `Gloves`, `Protection` (`57` deals) are `0%` populated** across all 6 protection facets (no extractor wired in `sports/snowboard/`), and **Snowboard `Goggles` (`43` deals) has zero technical filters**.
5. **Silent variant compare-price UI bug:** `paintCompare` in `previews/sport-filters.js:226-234` queries `.avg-price` instead of `.was-price`, so selecting a variant size never updates the card's displayed `Was $XX.XX` price.
6. **Severe interactive latency on MTB and Ski:** Single technical filter clicks take **`747–926 ms`** on MTB Tires (`6,703` rows) and **`494–926 ms`** on Ski (`5,490` rows); picking 3 MTB tire widths takes **`2,698 ms`**, and `Clear All` takes **`536–1,137 ms`** — 5×–10× over the `100 ms` responsive feel threshold.

### Testing Coverage Matrix

| Verification Area | Desktop (`1280×850`) | Mobile (`390×844`) | Code / Data Audit | Status & Notes |
|---|:---:|:---:|:---:|---|
| Complete sport × category sidebar inspection (5 sports, 55 categories) | Tested | Tested (5 core categories) | Verified | Local production-built HTML served via `ci/check_topbar.cjs` |
| Realistic multi-filter scenarios (Skate Deck, BMX Frame, MTB Tire, Ski, Snowboard) | Tested | Sheet open/count tested | Verified | Found Ski `191→192` bug, MTB `747–926 ms` latency, BMX `Seat Style` missing |
| Count accuracy, multi-select OR, cross-facet AND, single-chip removal, Clear All | Tested | Tested in CI (`ci/check_phone_filters.cjs`) | Verified | Verified Skate, BMX, MTB, Ski, Snowboard |
| Cards vs Table vs Across-stores parity & pagination (`24` mounted vs full count) | Tested | N/A (Cards only on phone) | Verified | Consistent across views; status reflects total matching, not `24` mounted cards |
| Search + Sort + Filter combined, Zero-result state, Deep link reload | Tested | Tested in CI | Verified | Deep link reload & ascending price sort while filtered verified |
| Browser Back/Forward on technical filters & Cross-sport isolation (`MTB → Ski`) | Tested | Tested in CI | Verified | Zero `mtb_*` parameter bleed into Ski |
| Raw `previous_data.json` vs rendered HTML coverage & retailer breakdown | N/A | N/A | Verified | All 5 sports, 105 retailers, 18,042 active deals |
| Live `https://shreddeals.com` origin & external retailer product pages | **Not verified** | **Not verified** | **Not verified** | Remote VM blocks arbitrary outbound hosts; audit ran on exact committed production HTML & JSON snapshots |
| Saved views (`localStorage`) round-trip across all 5 sports | Partial (`ci/check_my_stuff.cjs`) | Partial | Verified in `page.js` | Targeted for Codex `C-X2` browser regression expansion |

---

## 2. Sport × Category Filter Maturity Matrix

Ratings: **A** = Mature / Specialist-grade · **B** = Solid with targeted gaps · **C** = Functional but major coverage, ordering, or missing-filter gaps · **D** = Broken, dead, or severely incomplete.

| Sport | Category (Active Deals) | Completeness | Functional Correctness | Technical Accuracy | Data Coverage | Retailer Consistency | Usability | Performance | Automated Coverage | Overall |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Skate** | Decks (639) | A | A | A | B (Width 97%, WB 50%, Len 31%) | C (Zumiez 0% WB/Len) | A | A | A | **A-** |
| **Skate** | Trucks (109) | A | A | A (TruckFit) | B (Fit 100%, Size 63%) | C (SW/NHS/CCS 0% size) | B (31 size chips) | A | A | **B+** |
| **Skate** | Wheels (80) | A | A | A | A (Dia 93%, Duro 100%) | A | A | A | A | **A** |
| **Skate** | Bearings (25) | D | B | D (ABEC 0%) | D (0/25) | D | B | A | B | **D** |
| **Skate** | Sneakers (168) | B | A | B | C (Size 41%) | D (4/6 stores 0%) | A | A | B | **C** |
| **Skate** | Protection (61) | B | A | B | B (Type 100%, Size 61%) | C (SoCal/Zumiez/Tactics 0%) | A | A | B | **B** |
| **Skate** | Helmets (25) | D | **D (Size=0 bug)** | D (No cert/MIPS) | D | D | D | A | D | **D** |
| **Skate** | Packs (68) | C | A | C | D (Size 6%) | D | C (1-value chips) | A | B | **C-** |
| **Skate** | Apparel (682) | A | A | A | A (Type 100%, Size 89%) | B | A | A | A | **A-** |
| **Skate** | Completes (338) / Acc (79) | C | A | B | C (Brand pollution in Acc) | B | B | A | B | **C+** |
| **BMX** | All products (951) | B | B | B | B | B | C (`Type` 42 chips) | A | B | **B-** |
| **BMX** | Bikes (25) | B | A | B | B | C (Haro/Bike Mart 0% wheel) | B | A | B | **B-** |
| **BMX** | Frames & Forks (62) | B | A | B (Missing Race/FS) | C (TT 30%, Offset 11%) | C | B | A | B | **C+** |
| **BMX** | Wheels & Hubs (184) | B | A | C (`10T` before `9T`) | C (Hub 26%, Driver 5%, Holes 10%) | C | B | B | B | **C** |
| **BMX** | Tires & Tubes (57) | B | A | B | C (Width 25%) | D (Source/Albe's 0%) | A | A | B | **C** |
| **BMX** | Drivetrain (74) | C | A | C (No spindle dia) | D (Crank 1.4%, Teeth 31%) | C | B | A | B | **C-** |
| **BMX** | Bars & Steering (55) | C | A | C (No bar width) | D (Rise 5.5%, Reach 3.6%) | D | B | A | B | **D+** |
| **BMX** | Seats & Posts (66) | **D (`Seat Style` dead)** | **D (Mismatched cat)** | B | A in raw JSON (78%), D rendered (0%) | B | C | A | D | **D** |
| **BMX** | Helmets (76) / Protection (188) / Gloves (47) | A | A | B (Snow bleed: 1 item) | B (Size 70%, Cert 40%) | B | C (2,108 px tall) | B | A | **B** |
| **BMX** | Brakes (11) / Packs (68) / Apparel (21) | B | B | C (`26` out of order) | C (Pack vol 6%) | B | B | A | B | **C+** |
| **MTB** | Bikes (265) / Frames (49) | B | A | C (`frame_size` A-Z; `riding_type` 0.1%) | B (Size 88%, Travel 20%) | C (evo/BikesOnline low susp) | C (Cond #2; 1,721 px) | C | B | **C+** |
| **MTB** | Suspension (235) | C | A | C (No shock size/offset) | D (Fork travel 12.5%, Axle 3%) | D (Univ 0%) | B | C | B | **C-** |
| **MTB** | Wheels (408) | C | A | C (No freehub/internal width) | D (Axle 3.3%) | C | B | C | B | **C-** |
| **MTB** | Tires (1,203) | B | A | B (Missing Compound: 388 titles) | B (Width 83%, Casing 51%, TL 55%) | D (Cambria 1% width; Lost Co 4% TL) | C (22 width chips) | **D (`747–926 ms`)** | B | **C+** |
| **MTB** | Drivetrain (917) | C | A | C (No cassette range/mount) | C (Speed 47%) | D (Bike Mart 3%, BikesOnline 7%) | B | C | B | **C** |
| **MTB** | Brakes (422) | C | A | C (No 6-bolt/CL, 2/4-piston) | D (Rotors 34%; leaks Brake Parts) | D (evo/Cambria/Fanatik 0%) | B | C | B | **C-** |
| **MTB** | Cockpit (766) | **D (`Type` only!)** | A | **D (No clamp/post dia/length)** | D | D | B | C | C | **D** |
| **MTB** | Pedals (194) | A | A | A | A (Type 97%) | A | A | B | A | **A-** |
| **MTB** | Helmets (290) / Prot (258) / Gloves (139) / Goggles (41) | A | A | B (Snow cert bleed) | B (Size 84%) | B | C (1,954 px tall) | C | A | **B** |
| **MTB** | Packs (78) / Apparel (1,291) | A | A | A | A (Apparel size 91%) | A | B | C | A | **B+** |
| **Ski** | Skis (1,036) | A | **D (`191→192` bug)** | **D (6 facets A-Z!)** | C (Len 49%, Waist 72%, Rad 7%) | D (PG/SkiEss/House 0% len) | C (2,486 px; verbose labels) | **D (`494–926 ms`)** | B | **C-** |
| **Ski** | Boots (1,362) | A | B | **D (`flex`/`last`/`ability` A-Z)** | B (Flex 84%, Mondo 61%, Last 50%) | D (PG/Christy/Willis 0% mondo) | C (35 mondo chips; 2,701 px) | **D** | B | **C** |
| **Ski** | Bindings (292) | A | B | **D (`din`/`brake` A-Z)** | B (DIN 86%, Brake 46%) | D (PG 0% brake, GW 13%) | C (22 brake chips) | C | B | **C** |
| **Ski** | Poles (99) | D | C | **D (`Ski length` 0/99)** | D (0%) | D | C | B | C | **D** |
| **Ski** | Helmets (308) | A | B | C (12 bike helmets leaked!) | A (Size 87%, MIPS 65%) | B | B | C | B | **B-** |
| **Ski** | Goggles (262) | A | A | A | C (Lens shape 41%, Size 26%) | B | A | B | B | **B** |
| **Ski** | Backpacks (68) / Protection (14) | B | B | C (`Women's` dup chip) | B | B | B | B | B | **B-** |
| **Ski** | Apparel (2,049) | A | B | B (`Short Skis` misclassified) | C (Size 49%) | B | B | C | B | **B-** |
| **Snowboard** | All products (2,624) | B | **D (`4,690 px` / 25 secs)** | C | C | C | **D** | B | **D** | **D** |
| **Snowboard** | Snowboards (153) | A | A | A | D (Width 26%, Profile 22%, Flex 19%) | D (Tactics/Utah 90% vs Skipro/PG/Aspen 0–25%) | C (40 size chips; 2,384 px) | B | C | **C-** |
| **Snowboard** | Bindings (167) | A | A | A | B (Size 81%, Type 100%) | D (PG/Tactics 0% size) | A | B | C | **B-** |
| **Snowboard** | Boots (227) | A | A | **D (`boot_size` A-Z!)** | B (Lacing 71%, Size 63%) | D (Tactics/PG 0% size vs Skipro 100%) | C (26 size chips) | B | C | **C** |
| **Snowboard** | Helmets (24) / Gloves (32) / Protection (1) | **D (0% wired)** | **D (0/57)** | **D** | **D (0%)** | **D** | D (No specs shown) | A | **D** | **D** |
| **Snowboard** | Goggles (43) | **D (0 filters)** | **D** | **D** | **D** | **D** | D | A | **D** | **D** |
| **Snowboard** | Backpacks (60) / Apparel (1,917) | A | A | A | B (Apparel size 62%) | B | B | B | C | **B+** |

---

## 3. Comprehensive Filter Inventory & Data Quality Summary

### Catalog Scale & Filter Architecture Snapshot

| Sport | Active Deals | Stores | Brands | Filter Engine | Technical Facets Defined | Populated Facets | Dead / <5% Coverage Facets |
|---|---:|---:|---:|---|---:|---:|---|
| **Skate** | 2,274 | 16 | 213 | Hardcoded JS/HTML (9 cats) + `sport-filters.js` (Apparel) | 19 hardcoded + 3 tech | 21 | `Bearings:abec` (`0%`), `Helmets:protsize` (`0` shown) |
| **BMX** | 951 | 27 | 133 | `sport-filters.js` | 31 | 29 | `seat_style` (`0/0` dead), `condition` (`0%`), `crank_length` (`1.4%`), `stem_reach` (`3.6%`) |
| **MTB** | 6,703 | 30 | 272 | `sport-filters.js` | 30 | 30 | `riding_type` (`0.1%`), `condition` (`0.2%`), `axle` (`3.3%`), `rotor_mm` (`6.6%` across Brakes) |
| **Ski** | 5,490 | 19 | 214 | `sport-filters.js` (only sport with per-heading `ORDER`) | 33 | 33 | `condition` (`0.4%`), `Poles:length` (`0/99`), `radius` (`6.9%`), `Gloves` (`0` deals) |
| **Snowboard** | 2,624 | 13 | 185 | `sport-filters.js` | 24 | 18 | All 6 `protection` facets (`0/57 = 0%`); `Goggles` has 0 facets defined |

### Complete Per-Sport Inventory (Coverage, Distinct Values & Desktop Sidebar Metrics)

- **Skate (2,274 active):** Apparel `682`, Decks `639`, Completes `338`, Sneakers `168`, Trucks `109`, Wheels `80`, Accessories `79`, Packs `68`, Protection `61`, Helmets `25`, Bearings `25`.
  - Hardcoded facets: `Decks:size` `620/639 (97.0%)`, `Decks:length` `200/639 (31.3%)`, `Decks:wheelbase` `320/639 (50.1%)`, `Decks:deckshape` `38/639 (5.9%)`, `Decks:color` `74/639 (11.6%)`, `Wheels:diameter` `74/80 (92.5%)`, `Wheels:duros` `80/80 (100.0%)`, `Wheels:shape` `20/80 (25.0%)`, `Wheels:color` `22/80 (27.5%)`, `Trucks:trucksize` `69/109 (63.3%, 31 vals)`, `Trucks:truckOffers` `109/109 (100.0%)`, `Trucks:truckheight` `19/109 (17.4%)`, `Trucks:construction` `41/109 (37.6%)`, `Bearings:abec` `0/25 (0.0%)`, `Sneakers:shoesize` `69/168 (41.1%, 18 vals)`, `Protection:prottype` `61/61 (100.0%)`, `Protection:protsize` `37/61 (60.7%)`, `Packs:packtype` `68/68 (100.0%, 1 val)`, `Packs:packsize` `4/68 (5.9%, 1 val)`.
  - Technical facets (`sport-filters.js`): `apparel_type` `682/682 (100%)`, `apparel_gender` `267/682 (39.1%)`, `apparel_size` `605/682 (88.7%)`.
- **BMX (951 active):** Protection `188`, Wheels & Hubs `184`, Helmets `76`, Drivetrain `74`, Backpacks `68`, Seats & Posts `66`, Frames & Forks `62`, Tires & Tubes `57`, Bars & Steering `55`, Gloves `47`, Bikes `25`, Apparel `21`, Tools & Care `13`, Brakes `11`, Goggles `4`.
  - Technical facets: `kind` `811/951 (85.3%, 41 vals)`, `wheel_size` `128/328 (39.0%, 10 vals)`, `condition` `0/951 (0.0%)`, `hub_type` `54/209 (25.8%)`, `top_tube` `26/87 (29.9%, 16 vals)`, `drive_side` `54/283 (19.1%)`, `bar_rise` `3/55 (5.5%)`, `crank_length` `1/74 (1.4%)`, `teeth` `23/74 (31.1%, 19 vals)`, `tire_width` `14/57 (24.6%)`, `hub_holes` `18/184 (9.8%)`, `driver` `11/209 (5.3%)`, `seat_style` `0/0 (0.0% rendered vs 51/65 raw!)`, `stem_type` `4/55 (7.3%)`, `stem_reach` `2/55 (3.6%)`, `fork_offset` `7/62 (11.3%)`, `axle` `32/271 (11.8%)`, `material` `53/951 (5.6%)`, `color` `472/951 (49.6%)`, `protects` `315/315 (100%)`, `helmet_style` `69/315 (21.9%)`, `certification` `127/315 (40.3%)`, `rotational` `32/315 (10.2%)`, `prot_size` `222/315 (70.5%)`, `age` `315/315 (100%)`, `pack_type` `68/68`, `pack_volume` `4/68 (5.9%)`, `pack_features` `10/68`, `apparel_type` `21/21`, `apparel_gender` `9/21`, `apparel_size` `15/21`.
- **MTB (6,703 active):** Apparel `1,291`, Tires `1,203`, Drivetrain `917`, Cockpit `766`, Brakes `422`, Wheels `408`, Helmets `290`, Bikes `265`, Protection `258`, Suspension `235`, Pedals `194`, Tools & Care `147`, Gloves `139`, Packs & Hydration `78`, Frames `49`, Goggles `41`.
  - Technical facets: `kind` `3,950/3,951 (100%, 36 vals)`, `condition` `16/6,703 (0.2%)`, `power` `307/314 (97.8%)`, `suspension` `170/314 (54.1%)`, `frame_material` `203/314 (64.6%)`, `wheel_size` `1,438/2,160 (66.6%)`, `travel_mm` `109/549 (19.9%, 16 vals; Forks 8/64 = 12.5%, Rear Shocks 0/30)`, `frame_size` `276/314 (87.9%, 12 vals)`, `tire_width` `1,001/1,203 (83.2%, 22 vals)`, `axle` `23/692 (3.3%)`, `rotor_mm` `28/422 (6.6%; Rotors 21/61 = 34%, Brake Parts 5/83)`, `speed` `551/1,182 (46.6%)`, `casing` `616/1,203 (51.2%, 14 vals)`, `tubeless` `656/1,203 (54.5%)`, `pedal_type` `189/194 (97.4%)`, `pedal_material` `72/194 (37.1%)`, `pedal_thread` `23/194 (11.9%)`, `riding_type` `7/6,703 (0.1%)`, `protects` `689/728 (94.6%)`, `helmet_style` `218/728 (29.9%)`, `certification` `246/728 (33.8%)`, `rotational` `207/728 (28.4%)`, `prot_size` `608/728 (83.5%)`, `age` `689/728 (94.6%)`, `pack_type` `78/78`, `pack_volume` `46/78`, `pack_features` `39/78`, `apparel_type` `1,291/1,291`, `apparel_gender` `873/1,291`, `apparel_size` `1,178/1,291 (91.2%)`.
- **Ski (5,490 active):** Apparel `2,049`, Boots `1,362`, Skis `1,036`, Helmets `308`, Bindings `292`, Goggles `262`, Poles `99`, Backpacks `68`, Protection `14`, Gloves `0`.
  - Technical facets: `condition` `12/2,690 (0.4%)`, `ski_type` `595/2,690 (22.1%)`, `length` `561/1,135 (49.4%; Poles 0/99)`, `waist` `741/1,036 (71.5%)`, `radius` `71/1,036 (6.9%)`, `rocker` `248/1,036 (23.9%)`, `bindings` `400/1,036 (38.6%)`, `mondo` `826/1,362 (60.6%, 34 vals)`, `flex` `1,147/1,362 (84.2%)`, `last` `681/1,362 (50.0%)`, `sole` `805/1,654 (48.7%)`, `din` `252/292 (86.3%)`, `brake` `133/292 (45.5%, 21 vals)`, `walk` `116/1,362 (8.5%)`, `closure` `333/1,362 (24.4%)`, `goggle_size` `67/262 (25.6%)`, `goggle_fit` `45/262 (17.2%)`, `goggle_lens` `38/262 (14.5%)`, `lens_shape` `108/262 (41.2%)`, `helmet_shell` `138/308 (44.8%)`, `ability` `549/2,690 (20.4%)`, `gender` `3,381/5,490 (61.6%, 5 vals incl. dup "Women's")`, `protects` `322/322`, `helmet_style` `308/322`, `certification` `40/322 (12.4%)`, `rotational` `209/322 (64.9%)`, `prot_size` `280/322 (87.0%)`, `age` `322/322`, `pack_type` `68/68`, `pack_volume` `47/68`, `pack_features` `12/68`, `apparel_type` `2,049/2,049`, `apparel_size` `1,001/2,049 (48.9%)`.
- **Snowboard (2,624 active):** Apparel `1,917`, Boots `227`, Bindings `167`, Snowboards `153`, Backpacks `60`, Goggles `43`, Gloves `32`, Helmets `24`, Protection `1`.
  - Technical facets: `board_size` `118/153 (77.1%, 39 vals)`, `board_width` `39/153 (25.5%)`, `gender` `406/547 (74.2%)`, `ride_style` `135/547 (24.7%)`, `ability` `33/153 (21.6%)`, `profile` `34/153 (22.2%)`, `shape` `43/153 (28.1%)`, `flex` `104/547 (19.0%)`, `binding_size` `136/167 (81.4%)`, `binding_type` `167/167 (100%)`, `boot_size` `144/227 (63.4%, 25 vals)`, `lacing` `162/227 (71.4%)`, protection facets `0/57 (0.0%)`, `pack_type` `60/60`, `pack_volume` `44/60`, `pack_features` `12/60`, `apparel_type` `1,917/1,917`, `apparel_gender` `1,356/1,917`, `apparel_size` `1,193/1,917 (62.2%)`.

### Key Underlying Data Quality Findings

1. **Severe Retailer Coverage Chasms (Silent Exclusion Risk):** When a shopper clicks a core technical filter, entire major retailers disappear silently because their scrapers do not populate that spec:
   - **Skate:** `Sneakers:shoesize` is `98–100%` at CCS/SPoT but **`0%`** at Exodus (`0/37`), Tactics (`0/30`), Kinetic (`0/19`), and Zumiez (`0/12`) — hiding **59%** of skate shoes. `Decks:wheelbase` is **`0/253 (0%)`** at Zumiez (#1 deck store); `Decks:length` is `0%` at Zumiez/Sourceboards/Deathgear/CCS/Exodus (`31.3%` overall); `Trucks:trucksize` is `0%` at SkateWarehouse, NHS, Exodus, CCS (`63.3%` overall).
   - **Ski:** `length` is **`0%`** at Peter Glenn (`0/142`), Ski Essentials (`0/131`), and The House (`0/72`) — hiding **33%** of skis. `mondo` is **`0%`** at Peter Glenn (`0/156`), Christy Sports (`0/118`), and Willis (`0/85`) — hiding **26%** of boots. `brake` is **`0%`** at Peter Glenn (`0/65`) and `13%` at Gear West (`11/86`).
   - **Snowboard:** Board specs (`board_width` `25.5%`, `profile` `22.2%`, `shape` `28.1%`, `flex` `19.0%`, `ride_style` `24.7%`, `ability` `21.6%`) are `85–100%` populated ONLY at Tactics and Utah Ski, but **`0–25%`** at Skipro (#1 volume store), Peter Glenn, Aspen Ski and Board, Willis, and Exodus. Conversely, `boot_size` is **`0/50` at Tactics and `0/24` at Peter Glenn** (vs `100%` Skipro, `97%` Aspen).
   - **MTB:** `tire_width` is **`1/98 (1%)` at Cambria** (vs `91–100%` at Colorado Cyclist, Universal Cycles, The Lost Co.). `tubeless` is **`4%` at The Lost Co., `6%` at Cambria, `2%` at Fanatik** (vs `87%` Colorado Cyclist/Universal). `speed` is **`3%` at Bike Mart (`5/158`) and `7%` at Bikes Online (`5/68`)**. `rotor_mm` is **`0%` at evo, Cambria, and Fanatik**. `travel_mm` on Forks is only **`8/64 (12.5%)`** overall (`0%` at Universal Cycles).
   - **BMX:** `tire_width` is **`0/24` at Source BMX and `0/16` at Albe's** vs `93%` (`14/15`) at Powers BMX. `wheel_size` is `0/14` at Haro and `0/8` at Bike Mart. `crank_length` is **`1/74 (1.4%)`**; `bar_rise` **`3/55 (5.5%)`**; `stem_reach` **`2/55 (3.6%)`**; `driver` **`11/209 (5.3%)`**.
2. **Specs Present in Product Titles That We Are Not Extracting:**
   - **MTB Tires:** **388** tire titles state rubber compound (`3C`, `MaxxGrip`, `MaxxTerra`, `Addix`, `BlackChili`, `Gripton`) with no `Compound` filter; **161** tire titles state `EXO`, `EXO+`, `TR`, `TCS`, or `Tubeless` (e.g., Cambria `Maxxis Assegai 27.5" Folding MTB Tire - EXO`) yet lack `tubeless`.
   - **MTB Cockpit (`766` deals, #4 category):** **66** titles state clamp diameter (`31.8 mm` / `35 mm`), **96** state seatpost/dropper diameter (`30.9` / `31.6` / `34.9 mm`), and **108** are stems — yet Cockpit exposes **zero** technical filters beyond `Type`.
   - **MTB Brakes (`422` deals):** **31** titles state `6-Bolt` / `Centerlock`, **21** state `2-Piston` / `4-Piston`, and **6** brake adapters have rotor sizes in titles that are missed or mis-scoped.
   - **MTB Suspension (`235` deals):** **21/30** Rear Shocks state eye-to-eye × stroke (e.g., `210x55mm`) with no shock-size filter; `Fox 36 - Grip X2 - E-Optimized - 29" - 160mm - 2027 - Fanatik Outlet` misses `travel_mm: 160`.
   - **MTB Drivetrain (`917` deals):** **78** titles state cassette range or chainring teeth (`10-52T`, `11-50T`, `32T`) with no range/tooth filter.
   - **Ski Skis (`1,036` deals):** **18** ski titles contain explicit waist numbers yet lack `waist` (e.g., `Blizzard Stormbird 80 Ti Skis 2026`, `Dynastar M-Pro 108 Ti F-Team Skis 2026`, `Armada ARV 84 Short Skis 2025`).
   - **Snowboard Helmets (`24` deals):** Peter Glenn titles explicitly state `MIPS`, `Asian Fit`, `Women's` (e.g., `Giro Avera MIPS Asian Fit Helmet (Women's)`, `Smith Method MIPS Helmet (Women's)`), yet `0/24` have protection or gender specs rendered.
3. **Brand Pollution & Cross-Sport Misclassification:**
   - **Skate Brands:** Dimensions and generic words appear as selectable brands from NHS and Kinetic: `'9in'` (`5` items, e.g., `9in Colors Yellow Sheet Mob Skateboard Grip Tape`), `'1/8in'` (`3`, `1/8in Independent Genuine Parts Red Risers`), `'1/4in'` (`1`, `1/4in Krux Risers`), `'10in'` (`1`, `10in Black Sabbath Henry 1 Mob Skateboard Griptape`), `'Skate'` (`1`, `Skate Wagon Juke Joint Decks`).
   - **Ski Road/Bike Helmet Bleed:** **12** Gear West listings carry bike/skate certifications (`CPSC`, `EN 1078`) — including actual road cycling helmets (`Smith Ignite MIPS&reg;`, `Smith Network MIPS&reg;`, `Smith Trace MIPS&reg;`, with raw `&reg;` HTML entities unescaped) and `Destroyer EPS Certified Helmet`.
   - **MTB / BMX Snow Helmet Bleed:** `Demon Steel Crown Loadout — Helmet, Zero PLUS Shorts + Knee Pads` leaks `helmet_style: Snow` into both MTB and BMX.
   - **Ski Duplicate Gender Chip:** `Dakine Heli Pro 20L Backpack (Women's)` at Peter Glenn emits `gender: ["Women's"]` alongside `Women` (`3,536`), creating a 1-item duplicate chip `"Women's"`.
4. **Variant Availability Handling:**
   - `sports/facets.py:59` correctly filters out `available is False` variants when stores provide variant-level stock (e.g., Shopify stores like Skipro, Tactics, Colorado Cyclist). Non-Shopify scrapers (e.g., Peter Glenn, Tactics Snowboard Protection) emit `available: None`, which passes `is not False` — so out-of-stock sizes cannot be excluded for those retailers until variant availability is scraped.

---

## 4. Specialist Retailer Benchmark Comparison

Only **high-value gaps with realistic, extractable data sources** are recommended below (avoiding retailer bloat).

| Sport | Reference Retailers | What ShredDeals Already Matches / Exceeds | High-Value Missing Filters (Data-Backed) | Filters Intentionally Omitted (Low ROI / Unreliable Data) |
|---|---|---|---|---|
| **Skate** | Tactics, Skate Warehouse, CCS | Deck width/length/wheelbase, Wheel diameter/duro/shape, TruckFit deck compatibility, Apparel | **Helmets:** `Certification` (CPSC/ASTM F1492/Dual) & `Rotational (MIPS)` (reusing shared `protection.py`), fixing broken `Size`; **Bearings:** replace dead `ABEC` with `Rating / Type` (`Skate Rated`, `Swiss`, `Ceramic`, `G3/G2`) or hide `ABEC` | Concave depth (inconsistent across brands), deck ply/construction (rarely structured), shoe cup-vs-vulc (poor retailer metadata) |
| **BMX** | Source BMX, Dan's Comp, Albe's, Powers BMX | Top tube, Wheel size, Hub type, Drive side, Sprocket teeth, Tire width, Fork offset, Axle, Color, Protection | **Fix dead `Seat Style`** (Pivotal/Railed/Tripod + Combo); **Discipline (`Freestyle` vs `Race`)** on Bikes/Frames/Tires (Supercross/Haro/Source Race items already clearly tagged); **Bar Width** (`28"–30"`) & **Crank Spindle (`19mm`/`22mm`/`24mm`)** from descriptions/variants | Head/seat tube angles, BB height, upsweep/backsweep (rarely in titles/variants; high noise in prose descriptions) |
| **MTB** | Jenson USA, Worldwide Cyclery, Competitive Cyclist | Motor (E-MTB), Suspension type, Frame material/size, Wheel size, Tire width/casing/tubeless, Pedals, Protection, Main-vs-Spares `Type` | **Cockpit:** `Clamp diameter` (`31.8`/`35 mm`), `Seatpost/Dropper diameter` (`30.9`/`31.6`/`34.9 mm`), `Stem length` (`32–70 mm`); **Tires:** `Compound` (`3C MaxxGrip`, `MaxxTerra`, `Addix`, `BlackChili` — 388 titles); **Brakes:** `Rotor mount` (`6-Bolt`/`Centerlock`), `Pistons` (`2`/`4`); **Suspension:** `Rear shock size` (`eye-to-eye × stroke`, 21/30 titles); **Drivetrain:** `Cassette range` / `Chainring teeth` (78 titles) | Fork damper model, spoke count on MTB wheels, brake pad compound (too fragmented for current volume) |
| **Ski** | evo, SkiEssentials, Peter Glenn | Waist, Length, Rocker, Ski type, Mondo, Flex, Last, Sole/Boot-binding compat, DIN, Brake width, Goggles, Helmet shell, per-heading `ORDER` | **Poles:** replace dead `Ski length` with real `Pole length` (`100–135 cm` / `Adjustable`) extracted from variants/titles; **Ski `Touring / Alpine` parity** via existing `sole` + `walk` + `ski_type` (needs higher extraction coverage rather than new facets) | Ski weight in grams, core material, tip/tail dimensions (sparse across clearance feeds) |
| **Snowboard** | evo, Tactics | Board size/width/profile/shape/flex/ride style/ability, Binding size/type (Strap/Step On), Boot size/lacing (BOA/Dual BOA/Step On) | **Wire shared `protection.py`** for Helmets/Gloves/Protection (MIPS, Cert, Size, Age); **Share Ski's 4 Goggle facets** (`Frame size`, `Fit`, `Lens`, `Lens shape`) on Snowboard `Goggles` (`43` deals); extend `Gender` to Helmets/Goggles/Gloves; add **Mounting system** (`4×2`, `Channel`, `Step On`) on Bindings if data supports it | Sidecut radius, base type (sintered vs extruded — low coverage outside Tactics) |

---

## 5. Detailed Findings by Severity

### Critical Findings

#### C1. Snowboard `All products` Dumps All 25 Filter Sections (`4,690 px` Sidebar)
- **Classification:** `Verified Defect` (Frontend / Page Build)
- **Evidence:** Desktop browser audit (`1280×850`) measured Snowboard `all` at **`4,690 px`** height with **25 visible sections** (`Size (cm)` 40 chips, `Boot size (US)` 26 chips, `Apparel size` 20 chips, `Binding size`, `Profile`, `Shape`, `Flex`, `Lacing`, etc.) compared to **`651 px` (7 sections)** on both MTB `all` and Ski `all`. Verified `0/18` `data-for` attributes in `snowboard/sale_items_chart.html` vs `33/33` in `ski/sale_items_chart.html`.
- **Reproduction:** Open `/?sport=snowboard` (default `All products`) on desktop and inspect `#filterDrawer`.
- **Root Cause:** `page.py:1702-1755` defines `ski_section_owners`, `bmx_section_owners`, and `mtb_section_owners`, and `page.py:3029-3035` dispatches only `ski`, `bmx`, and `mtb` — omitting `snowboard`. Without `data-for`, `syncTypeSections` (`page.js:985-1004`) never hides technical sections on `all`.
- **Remediation:** Replace the 3 sport-specific helpers with one generic `sport_section_owners(sport, key)` driven directly from `sports.facets.definitions_for(sport)` and `sports.headings.headings(sport)` (retaining backwards-compatible wrappers for existing callers). Add regression tests asserting every non-default sport stamps `data-for` on category-scoped sections.

#### C2. Ski Chip Counts Off by +1 & Misclassified Short Ski Bypasses Every Ski Filter
- **Classification:** `Verified Defect` (Scraper Classification + Frontend Defense-in-Depth)
- **Evidence:** On `/?sport=ski&type=skis`, `Ski length: 170–179 cm` displays chip count **`191`** but clicking returns **`192` deals**; adding `Waist: 85–94 mm` displays **`49`** but returns **`50`**. The exact extra item is **`Armada ARV 84 Short Skis 2025`** (`Skipro`, `https://skipro.com/products/arv-84-short-flat-45w`), which has `catalogJson.part = "Skis"` and `technicalCatalog.part = "Apparel"`.
- **Reproduction:** Visit `/?sport=ski&type=skis`, note `170–179 cm` shows `191`, click it → status bar shows `192 deals` and `Armada ARV 84 Short Skis 2025` appears despite being an `84 mm` short ski.
- **Root Cause:**
  1. `sports/apparel.py:38` matched `"Short"` in `"Armada ARV 84 Short Skis 2025"` and `apparel_merge.py` overwrote its `technicalCatalog` record with `part: "Apparel"`.
  2. In `previews/sport-filters.js:100-104`, `allows()` checks `applies(f, item.part)`. Because `item.part` is `"Apparel"`, `applicable` evaluates to `false` for `length`/`waist`, so `allows()` returns `true` for EVERY Ski filter while `counts()` excludes it.
- **Remediation:** (1) Exclude `\bskis?\b|\bsnowboards?\b` in `sports/apparel.py:_NOT_APPAREL` and ensure apparel merge never overwrites an existing gear URL (Claude `C-C1`); (2) in `page.js` / `previews/sport-filters.js`, always pass the row's authoritative `row.dataset.part` into `allows(url, part)` and `counts()` so a divergent `technicalCatalog.part` can never silently bypass category filters (Antigravity `C-A2`).

#### C3. Snowboard Protection/Helmets/Gloves 100% Dead (`0/57`) & Goggles Unfiltered (`43` Deals)
- **Classification:** `Verified Defect` / `Missing Capability` (Scraper Wiring + Facet Config)
- **Evidence:** `sports/snowboard/facets.py:26` registers all 6 protection facets for `("Helmets", "Protection", "Gloves")`, yet `0/57` items have any protection specs populated (`Helmets: 24`, `Gloves: 32`, `Protection: 1` — desktop sidebar shows `0` technical sections for all three). Real Peter Glenn titles like `Giro Avera MIPS Asian Fit Helmet (Women's)` and `Smith Method MIPS Helmet (Women's)` already carry `gender: ["Women's"]`, which is also dropped because `gender` in `sports/snowboard/facets.py:12` is scoped only to `("Snowboards", "Bindings", "Boots")`. Meanwhile, `Goggles` (`43` deals) has zero technical facets defined.
- **Root Cause:** Zero modules under `sports/snowboard/` invoke `sports/protection.py` extraction during scraping/enrichment, and `sports/snowboard/facets.py` never adds Ski's shared goggle facets or extends `gender` to protection/goggles.
- **Remediation:** Wire `sports/protection.py` into Snowboard's scraper/enrichment pipeline, expand Snowboard `gender` scope to include `Helmets`, `Goggles`, `Gloves`, `Protection`, and share Ski's 4 goggle facets (`goggle_size`, `goggle_fit`, `goggle_lens`, `lens_shape`) with Snowboard (Claude `C-C2`).

---

### High Findings

#### H1. 11 Technical Facets Render in Broken Alphabetical Order Across 4 Sports
- **Classification:** `Verified Defect` (Shared Facet Builder)
- **Evidence (Verified directly in built production HTML):**
  - **Ski (8 facets):** `waist` (`105–114 mm, 115 mm and wider, 85–94 mm, 95–104 mm, Under 85 mm`), `length` (`100–109 cm … 190–199 cm, Under 100 cm`), `radius` (`Long, Medium, Short`), `flex` (`Medium, Soft, Stiff, Very stiff`), `last` (`Medium, Narrow, Wide`), `din` (`11–13, 14 and up, Up to 10`), `brake` (`100 mm … 140 mm, 70 mm … 95 mm`), `ability` (`Advanced, Beginner, Expert, Intermediate`).
  - **Snowboard (1 facet):** `boot_size` (`1, 10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5, 14, 15, 2, 3, 3.5 …`).
  - **MTB (1 facet):** `frame_size` (`L, M, S, S1…S6, XL, XS, XXL`).
  - **BMX (2 facets):** `driver` (`10T, 9T`), `apparel_size` (`S, M, L, XL, XXL, 30, 32, 34, 26`).
- **Root Cause:** `sports/facets.py:67-70` falls back to raw lexicographical string sort (`value`) whenever a field lacks an explicit `order` tuple.
- **Remediation:** Add explicit `order` tuples for categorical/range facets (`waist`, `length`, `radius`, `flex`, `last`, `din`, `ability`, `frame_size`) AND implement a natural numeric-aware fallback sort key in `sports/facets.py:ordered()` (handling leading `"Under "`/`"Up to "` first, numeric floats/integers numerically, and `"26"` in `apparel_size`) (Claude `C-C1`).

#### H2. BMX `Seat Style` 100% Dead Despite 78% Populated Data
- **Classification:** `Verified Defect` (Facet Config)
- **Evidence:** `catalogs/bmx/previous_data.json` has **`51/65 (78%)`** Seats & Posts items populated with `seat_style` (`Pivotal: 45, Railed: 5, Tripod: 1`), yet visiting `/?sport=bmx&type=seats-posts` renders **`0`** `Seat Style` section (`seatStyleOnSeatsAndPosts: { exists: false }`).
- **Root Cause:** `sports/bmx/facets.py:23` defines `"categories": ("Seating",)` — the old pre-rename category — omitting `"Seats & Posts"`. (Every other BMX facet in that file was updated to include both names.) Additionally, `sports/bmx/dans.py:234` only extracts `seat_style` for `kind == "Seats"`, missing `"Seatposts"` and `"Combo"` (6 titles).
- **Remediation:** Change line 23 to `("Seating", "Seats & Posts")` and extend `dans.py:234` to `("Seats", "Seatposts")` plus `"Combo"` detection (Claude `C-C1`).

#### H3. Skate `Helmets` `Size` Filter Always Renders Empty (`Size(0)`) & Lacks Cert/MIPS Filters
- **Classification:** `Verified Defect` + `Missing Capability` (Frontend + Data)
- **Evidence:** On `/?sport=skate&type=helmet` (`25` deals, including `TGM Pro Tec Helmet Classic Skate` and `evo Triple 8 Sweatsaver` with `protsize: xs`), the sidebar opens a `Size` section containing **zero visible chips (`Size(0)`)**. Furthermore, Skate `Helmets` has none of the `Certification` (`CPSC`, `ASTM F1492`, `Dual certified`) or `Rotational (MIPS)` filters that MTB, BMX, and Ski already provide.
- **Root Cause:** `page.py:2754` assigns `data-for="Protection Helmets"` to `protsizeFilters`, but `page.js:679` hardcodes `part: "Protection"` in `SPEC_FACETS`, causing `page.js:1280` (`if ((row.dataset.part || "") !== facet.part) continue;`) and `rowMatches()` (`page.js:1823`) to skip every `Helmets` row.
- **Remediation:** Support multi-part `parts: ["Protection", "Helmets"]` in `SPEC_FACETS` (`page.js:679, 1280, 1823`) (Antigravity `C-A2`), and wire shared `protection.py` helmet facets (`certification`, `rotational`) onto Skate `Helmets` (Claude `C-C3`).

#### H4. `SportSpecFilters.paintCompare` Never Updates Displayed Card `Was` Price
- **Classification:** `Verified Defect` (Frontend)
- **Evidence:** `paintCompare` (`previews/sport-filters.js:226-234`) runs `const was = node.querySelector('.avg-price');` and checks `/^Was\s/`. Deal cards render the compare-at price in `.was-price`, not `.avg-price`, so `was` is always `null` or non-matching and the card's strikethrough `Was $XX.XX` stays stuck at the default variant's MSRP when a shopper filters to a specific size/spec variant with a different compare price.
- **Remediation:** Query `node.querySelector('.was-price, .avg-price')` and add a JS unit test verifying variant compare-price painting updates `.was-price` and restores on clear (Antigravity `C-A2`).

#### H5. Severe Interactive Latency (`747–926 ms` / Click) on MTB and Ski
- **Classification:** `Verified Defect` (Frontend Performance)
- **Evidence:** Measured in headless Chromium (`1280×850`, local assets only, zero network):
  - **MTB Tires (`6,703` total rows):** Click `29"` = **`747 ms`**; click `Tubeless ready` = **`821 ms`**; click 3 widths (`2.4`, `2.5`, `2.6`) = **`2,698 ms` (`~900 ms`/click)**; `Clear All` = **`536–1,137 ms`**.
  - **Ski Skis (`5,490` total rows):** Click `170–179 cm` = **`494 ms`**; click 2 waist chips (`85–94 mm`, `95–104 mm`) = **`926 ms`**.
  - **Category switching:** MTB `all` = **`850 ms`**, Ski `all` = **`738 ms`**, BMX `Brakes` = **`941 ms`**.
- **Root Cause:** Every filter click synchronously runs `applyFilters()`, which loops over all ~6,700 DOM `<tr>` rows (reading `row.dataset.*`, toggling `classList`, recomputing `SportSpecFilters.counts()` across all active facets and all ~6,700 rows without pre-indexing by `part` or caching candidate arrays, and rebuilding DOM counts/order).
- **Remediation:** Partition/index rows by `part` (so MTB Tires touches only `1,203` rows instead of `6,703`, a **5.6×** reduction), cache plain-JS row metadata / pre-indexed spec maps to avoid repeated `HTMLElement.dataset` and DOM reads inside hot loops, and capture identical production-scale before/after multi-filter benchmarks coordinated with Codex for the Performance Drift Monitor (Antigravity `C-A3` + Codex `C-X2`).

#### H6. MTB `Cockpit` (`766` Deals, #4 Category) Has Zero Technical Filters Beyond `Type`
- **Classification:** `Missing Capability` (Data + Facets)
- **Evidence:** MTB `Cockpit` is the 4th-largest category in the entire MTB catalog (`766` active deals: handlebars, stems, dropper posts, grips, saddles), yet exposes **only `Type` (`kind`)**. Audit of titles alone found **66** clamp diameters (`31.8`/`35 mm`), **96** seatpost/dropper diameters (`30.9`/`31.6`/`34.9 mm`), and **108** stems (plus variant options in Shopify/retailer feeds).
- **Remediation:** Add `clamp_mm` (`31.8 mm`, `35 mm`), `post_diameter_mm` (`30.9 mm`, `31.6 mm`, `34.9 mm`), `dropper_travel_mm`, and `stem_length_mm` to `sports/mtb/` extraction and `sports/mtb/facets.py` (scoped to `Cockpit`) (Claude `C-C4`).

#### H7. Systemic Retailer Coverage Chasms Causing Silent Exclusion Across All 5 Sports
- **Classification:** `Data Quality Gap` (Scrapers & Extractors)
- **Evidence:** Detailed in Section 3 above — top offenders hiding >25% of legitimate listings when shoppers filter:
  - **Skate:** `Sneakers:shoesize` (`0%` at Exodus, Tactics, Kinetic, Zumiez); `Decks:wheelbase` (`0/253` at Zumiez); `Trucks:trucksize` (`0%` at SkateWarehouse, NHS, Exodus, CCS).
  - **Ski:** `length` (`0%` at Peter Glenn, Ski Essentials, The House); `mondo` (`0%` at Peter Glenn, Christy Sports, Willis); `brake` (`0%` at Peter Glenn, `13%` Gear West).
  - **Snowboard:** `boot_size` (`0/50` Tactics, `0/24` Peter Glenn); board specs `profile`/`width`/`flex`/`shape` (`0–25%` at Skipro, Peter Glenn, Aspen, Willis, Exodus).
  - **MTB:** `tire_width` (`1/98` Cambria); `tubeless` (`4%` Lost Co., `6%` Cambria, `2%` Fanatik — 161 title misses); `rotor_mm` (`0%` evo/Cambria/Fanatik); `speed` (`3%` Bike Mart, `7%` Bikes Online); `travel_mm` (`12.5%` on Forks).
  - **BMX:** `tire_width` (`0/24` Source BMX, `0/16` Albe's); `crank_length` (`1.4%`), `bar_rise` (`5.5%`), `stem_reach` (`3.6%`), `driver` (`5.3%`).
- **Root Cause:** Non-Shopify scrapers omit variant-option extraction; `sports/bmx/dans.py:160-184` drops multi-variant descriptions and misses composite option strings like `"170mm / Black"`; MTB `tubeless` requires explicit `"tubeless"` instead of recognizing `TR`/`TCS` on tire listings.
- **Remediation:** Targeted scraper/extractor fixes in Claude's lane (`C-C3`, `C-C4`). Never invent missing technical specifications or silently treat unknown values as known.

---

### Medium Findings

#### M1. Ski `Poles` Shows Dead `"Ski length"` (`0/99`) & Mis-scoped Protection Facets
- **Classification:** `Verified Defect` (Facet Config + Data)
- **Evidence:** `sports/ski/facets.py:8` scopes `length` (`label: "Ski length"`) to `("Skis", "Poles")` — `0/99` Poles have length extracted (so the section hides, leaving Poles with ONLY `Brand` and `Gender`), and if populated it would mislabel pole lengths as `"Ski length"`. Also `ORDER` lines 47–48 attach `helmet_style`/`rotational` to `Gloves` and `Protection`, and Ski has `0` Gloves deals.
- **Remediation:** Split `pole_length` (`100–135 cm`, `Adjustable`) for `Poles` with variant/title extraction, and clean up `Protection`/`Gloves` facet scoping (Claude `C-C3`).

#### M2. Ski Duplicate Gender Chip (`"Women"` vs `"Women's"`) & Cross-Sport Helmet Bleed
- **Classification:** `Verified Defect` (Data Normalization & Scraper Filter)
- **Evidence:** (1) `Dakine Heli Pro 20L Backpack (Women's)` at Peter Glenn emits `gender: ["Women's"]` on Ski, creating a 1-item chip alongside `Women` (`3,536`). (2) **12** Gear West listings on Ski carry bike/skate certs — including road cycling helmets `Smith Ignite MIPS&reg;`, `Smith Network MIPS&reg;`, `Smith Trace MIPS&reg;` (plus unescaped `&reg;`). (3) `Demon Steel Crown Loadout` leaks `helmet_style: Snow` into MTB and BMX.
- **Remediation:** Normalize Ski `gender` (`"Women's"` → `"Women"`, `"Men's"` → `"Men"`) in `sports/ski/` (`C-C1`); filter CPSC/EN-1078-only road/bike helmets out of Gear West's Ski feed and unescape HTML entities in titles (`C-C3`); exclude snow loadout bundles from MTB/BMX.

#### M3. Skate Brand Pollution & Dead `Bearings:abec` (`0/25`)
- **Classification:** `Data Quality Gap` + `Verified Defect` (Brand Extractor + Facet)
- **Evidence:** Skate Brand filter includes `'9in'` (5), `'1/8in'` (3), `'1/4in'` (1), `'10in'` (1), `'Skate'` (1) from NHS and Kinetic riser/griptape/deck titles (leading dimension stripped as brand). Skate `Bearings:abec` is `0/25 (0.0%)` because modern bearings (`Bronson G3`, `Andale Pro Rated`, `Independent GP-S Skate Rated`) do not use ABEC ratings.
- **Remediation:** Strip leading fractional/inch dimensions (`^\d+(?:/\d+)?in\b`) before Skate brand extraction in NHS/Kinetic and add `Skate Wagon` to known brands. Replace or supplement `ABEC` with `Rating / Type` (`Skate Rated`, `Swiss`, `Ceramic`, `ABEC`) or keep `ABEC` hidden when zero-populated (Claude `C-C3`).

#### M4. Sidebar Ordering on MTB/BMX/Snowboard, Verbose Labels, & Long Chip Lists
- **Classification:** `Usability Gap` (Frontend / Config — **visual proposal required before C-A4 implementation**)
- **Evidence:**
  - Desktop sidebar heights exceed 2.5–3× viewport height on key categories: **Ski Boots `2,701 px`**, **Ski Skis `2,486 px`**, **Snowboard Snowboards `2,384 px`**, **BMX Helmets `2,108 px`**, **Ski Bindings `2,079 px`**, **MTB Helmets `1,954 px`**.
  - Long chip lists: BMX `Type` (`41` chips, also shown on `All products` = `1,777 px`), Snowboard `Size (cm)` (`39`), Ski `Boot size (Mondo)` (`34`), MTB `Type` (`36`), Skate `Trucks:trucksize` (`31`), Snowboard `Boot size (US)` (`25`), MTB `Tire width` (`22`), Ski `Brake width` (`21`).
  - Only Ski defines per-heading `ORDER` in `facets.py`. On MTB, dead `Condition` (`0.2%`, 16 items) renders at position #2 right below `Brand` on Bikes, above `Motor`, `Suspension`, `Wheel size`, and `Frame size`.
  - Verbose Ski labels: `"Waist width (stated or model number)"`, `"Flex (stated or model number)"`, `"DIN (stated or model number)"` wrap onto 2 lines; `MTB riding_type` chips render lowercase (`dirt jump`, `downhill`, `enduro`, `trail`).
- **Remediation (Safeguarded for filter visibility):**
  - Define per-heading `ORDER` for MTB, BMX, and Snowboard (putting core shopper specs first and demoting `Condition` to last, matching Ski) (Claude `C-C4`).
  - Shorten Ski labels (`"Waist width"`, `"Flex"`, `"DIN"`) moving `"stated or model number"` into the existing tooltip (`tip`) and Title-case `MTB riding_type` (Claude `C-C1`).
  - For **C-A4 (Antigravity):** Present visual mockups/comparisons to the owner **before** implementing any sidebar layout or chip-density refinement. **Hard rule:** comprehensive, visible filters (Tactics-inspired and expanded) are a core ShredDeals differentiator — never hide useful filtering capabilities merely to shrink sidebar height.

#### M5. High-Value Missing Technical Filters on MTB & BMX (Title-Backed)
- **Classification:** `Missing Capability` (Data + Facets)
- **Evidence:**
  - **MTB Tires:** **388** titles state compound (`3C MaxxGrip`, `MaxxTerra`, `Addix`, `BlackChili`) — major specialist-retailer filter.
  - **MTB Brakes:** **31** titles state `6-Bolt` vs `Centerlock`, **21** state `2-Piston` vs `4-Piston`; also `rotor_mm` leaks 5 `Brake Parts` adapters when filtering Brakes.
  - **MTB Suspension:** **21/30** Rear Shocks state eye-to-eye × stroke (`210×55mm`, `230×60mm`) with no shock dimension filter.
  - **BMX:** No `Freestyle` vs `Race` discipline filter despite dedicated race frames/tubes (`Supercross ENVY RS7`, `Haro`, `Source Race Inner Tube`).
- **Remediation:** Implement in Claude `C-C4`.

---

### Low Findings & Intentional Design Decisions

#### L1. Dual Filter Architecture (Skate Hardcoded vs `sport-filters.js`)
- **Classification:** `Intentional Design Decision` (Historical Debt)
- **Context:** Skate's 9 original categories use bespoke `SPEC_FACETS` / `TruckFit` code in `page.js:666-765`, while Skate Apparel and the other 4 sports use the declarative `previews/sport-filters.js` engine.
- **Recommendation:** **Do NOT rewrite Skate Decks/Trucks/Wheels** (they are mature, well-tested, and `TruckFit` has specialized deck-fit math). Only fix the targeted `Helmets:protSizes` bug (`C-A2`) and optionally share `protection.py` helmet specs onto Skate `Helmets` (`C-C3`).

#### L2. Low-Utility 1-Value Facets & Minor Noise
- **Classification:** `Data Quality Gap`
- **Evidence:** Skate `Packs:packtype` has only 1 value (`Backpack: 68/68`) and `Packs:packsize` has `4/68 (5.9%)` with 1 value (`15–24L`); BMX `pack_volume` is `4/68 (5.9%)` with 1 value; BMX `pack_features` lists `'Skateboard straps'`; Ski `condition` is `12/2,690 (0.4%)` and MTB `riding_type` is `7/6,703 (0.1%)`.
- **Recommendation:** Evaluate during visual review (`C-A4`) whether 100%-matching single-value facets (like `Packs:packtype = Backpack` where every item is identical) should be suppressed while keeping all genuinely narrowing filters visible.

#### L3. BMX `Type` (`kind`) on `All products`
- **Classification:** `Intentional Design Decision`
- **Context:** `page.py:1730-1731` intentionally leaves BMX `kind` unmarked so `All products` keeps it, resulting in 42 chips (`1,777 px` sidebar) on BMX `All`. Preserve intentional behavior unless the owner approves a visual refinement in `C-A4` or MTB-style `"main"` scoping in `C-C4`.

---

## 6. Architecture, Performance & Coordination Safeguards

1. **Zero Redundant Engines:** All non-Skate fixes and new technical facets (`Cockpit`, `Tires:compound`, `Snowboard:protection/goggles`, `Poles:length`) plug directly into the existing declarative `sports/*/facets.py` + `previews/sport-filters.js` pipeline — **zero new JS filter engines** and **zero duplicate catalog payloads**.
2. **Track 4 External JSON Compatibility:**
   - Moving `#catalogJson` and `#technicalCatalog` into `catalog.json` and `technical.json` (Track 4.2 in `docs/next-level-plan.md`) preserves the exact JSON schema.
   - Fixing `MTB`/`Ski` filter click latency in `C-A3` by partitioning/pre-filtering rows by `part`, caching plain-JS spec maps & match memos, and using an O(N) Schwartzian key sort in `orderRows()` improves interaction latency by 39%–72% without tripping the Performance Drift Monitor (`ci/performance_browser.cjs`).
3. **Shared-File, Category & Data-Contract Coordination:**
   - **File ownership boundaries:**
     - **Antigravity:** `page.py` (HTML/section wiring only), `page.js`, `page.css`, `mobile.css`, `previews/sport-filters.js`, `navigation/page.{js,css}`, `navigation/sport-filters.js`, `navigation/mobile.css`.
     - **Claude:** `sports/`, `sports/*/facets.py`, `sports/facets.py`, `sports/headings.py`, `stores/`, `search_index.py`, `top_deals.py`.
     - **Codex:** `test_filter_invariants.py`, `ci/check_sport_filters.cjs`, `ci/browser_plan.cjs`, Performance Drift Monitor (`ci/performance_browser.cjs` / `ci/performance_metrics.py`) scenario expansion.
   - **Category definitions:** `sports/headings.py` and `sports/*/facets.py` remain the single source of truth for menu headings and facet categories. `C-A1` makes `page.py` read them dynamically via `sports.facets.definitions_for(sport)` and `sports.headings.headings(sport)` so future category or sport additions by Claude never break `data-for` gating again.
   - **Data contracts:** Keep `#catalogJson`, `#technicalCatalog` (and Track 4's `catalog.json`/`technical.json`), URL query parameter names (`mtb_*`, `ski_*`, `snow_*`, `bmx_*`, Skate params), `localStorage` keys, and saved-view formats **100% unchanged**. New technical facets added by Claude (`C-C2`, `C-C3`, `C-C4`) use additive URL params and automatically flow through `SportSpecFilters` and `C-A1`/`C-A2`/`C-A3` without frontend schema changes.
   - **Performance Drift coordination (`C-A3` ↔ Codex):** `C-A3` (PR #470) commits `ci/bench_filter_latency.cjs` following `ci/performance_browser.cjs` conventions (serial isolated trials, local-only routing, double-rAF paint barrier, 3-run medians) across production-scale MTB (`6,728` rows), Ski (`5,527` rows), Snowboard (`2,638` rows), and BMX (`954` rows) catalogs using identical multi-filter scenarios (`MTB 29" + Tubeless + 2.4/2.5/2.6" + Clear All`, `Ski 170–179 cm + 85–94/95–104 mm + Clear All`), structured so Codex (`C-X2`) can fold those exact scenarios directly into `ci/performance_browser.cjs` / `ci/performance_metrics.py`.

---

## 7. Prioritized Wave C Remediation Backlog (Split by Lane)

Cross-referenced against `docs/next-level-plan.md` so there is **zero duplication** with Tracks 1–8.

### Lane 1 — Antigravity (Page UI, `page.py`, `page.js`, `previews/sport-filters.js`)

| Priority | ID | Task | Files Touched | Impact |
|---|---|---|---|---|
| **P0** | **C-A1** | **Fix Snowboard `All products` `4,690 px` explosion:** unify `*_section_owners()` into generic `sport_section_owners(sport, key)` in `page.py` so Snowboard (and all future sports) stamps `data-for` cleanly. | `page.py`, `test_snowboard_all_types.py`, `_config.yml` | Cuts Snowboard `all` sidebar from `4,690 px` (25 secs) → `644 px` (7 secs) |
| **P0** | **C-A2** | **Fix 3 verified live frontend filter bugs:** (1) support multi-part `SPEC_FACETS` (`Protection` + `Helmets`) in `page.js` so Skate `Helmets` `Size` works; (2) query `.was-price, .avg-price` in `SportSpecFilters.paintCompare`; (3) pass authoritative `row.dataset.part` into `SportSpecFilters.allows()` / `counts()` so mis-typed items cannot bypass category filters. | `page.js`, `previews/sport-filters.js`, `navigation/*`, `test_sport_facets.py` | Fixes 3 confirmed production bugs (H3, H4, defense-in-depth for C2) |
| **P1** | **C-A3** | **MTB & Ski filter responsiveness optimization:** pre-filter in-memory rows by `part`, cache plain-JS spec maps & match memos in `page.js` & `previews/sport-filters.js`, use an O(N) Schwartzian key sort in `orderRows()`, capture identical production-scale before/after multi-filter benchmarks, and expose `ci/bench_filter_latency.cjs` for Codex's Performance Drift Monitor. | `page.js`, `previews/sport-filters.js`, `navigation/*`, `ci/bench_filter_latency.cjs`, `test_facet_visibility.py` | Cuts MTB 6-step combo by **63.9%** (`4,919.6 → 1,776.7 ms`, **2.77×**) and Ski 4-step by **39.5%** (`2,039.4 → 1,234.6 ms`, **1.65×**) |
| **P1** | **C-A4** | **Sidebar usability polish (VISUAL PROPOSAL FIRST):** present before/after visual proposals to the owner before writing code. Preserve comprehensive, visible filters (Tactics-inspired differentiator); never hide useful filters just to reduce height. Focus on tooltip clarity, scannable chip density/alignment, and any owner-approved cleanup of redundant 1-value facets. | Visual mockup first; then `page.css`, `mobile.css`, `page.py`, `page.js` | Cleaner scannability while preserving full filter visibility |

### Lane 2 — Claude (Data, Scrapers, Extraction, `sports/*/facets.py`, Classification)

| Priority | ID | Task | Files Touched | Impact |
|---|---|---|---|---|
| **P0** | **C-C1** | **Quick high-impact facet & data bugfix bundle:** (1) fix natural/explicit value ordering in `sports/facets.py` + `sports/{ski,snowboard,mtb,bmx}/facets.py` (fixes all **11** A–Z ordering bugs); (2) fix BMX `seat_style` `("Seating", "Seats & Posts")` + Seatposts/Combo; (3) fix `Armada ARV 84 Short Skis` apparel misclassification + Ski `"Women's"` → `"Women"` normalization; (4) shorten verbose Ski labels into `tip` & Title-case MTB `riding_type`. | `sports/facets.py`, `sports/*/facets.py`, `sports/apparel.py`, `sports/bmx/dans.py`, `sports/ski/*`, tests | Resolves 15+ verified live defects in one focused data PR |
| **P0** | **C-C2** | **Snowboard Protection, Helmets, Gloves & Goggles parity:** wire `sports/protection.py` extraction into `sports/snowboard/`, expand Snowboard `gender` to protection/goggles, and share Ski's 4 goggle facets (`goggle_size`, `goggle_fit`, `goggle_lens`, `lens_shape`) onto Snowboard `Goggles`. | `sports/snowboard/*`, tests | Brings Snowboard Helmets/Gloves/Goggles from `0%` to Ski parity |
| **P1** | **C-C3** | **High-ROI retailer coverage & title-extraction wave (Ski + Snowboard + Skate):** (1) Ski: extract `length`/`mondo`/`brake` for Peter Glenn, Ski Essentials, Christy Sports, Willis, The House + fix 18 title-waist misses + separate `Poles:pole_length` + filter Gear West road helmets & unescape `&reg;`; (2) Snowboard: extract `boot_size` at Tactics/Peter Glenn & board specs at Skipro/Peter Glenn/Aspen; (3) Skate: fix NHS/Kinetic brand pollution (`9in`, `1/8in`, `1/4in`, `10in`, `Skate`), extract `shoesize` at Exodus/Tactics/Kinetic/Zumiez & `trucksize` at SW/NHS/Exodus/CCS, wire `protection.py` cert/MIPS onto Skate `Helmets`, replace dead `Bearings:abec`. | `sports/ski/*`, `sports/snowboard/*`, `stores/*`, Skate extractors, tests | Eliminates silent exclusion of 26%–59% of deals across top retailers |
| **P1** | **C-C4** | **MTB & BMX technical depth + coverage wave:** (1) MTB: add `Cockpit` specs (`clamp_mm`, `post_diameter_mm`, `stem_length_mm`), `Tires:compound` (388 titles), `Brakes:mount`/`pistons`, `Suspension:shock_size` (21/30 titles), fix 161 MTB `tubeless` (`TR`/`TCS`/`EXO`) misses, Cambria `tire_width` (`1/98`), Bike Mart `speed`, and `rotor_mm` scoping; (2) BMX: fix `tire_width` at Source/Albe's (`0%`), improve `crank_length`/`bar_rise`/`stem_reach`/`fork_offset` variant+description extraction, add `Freestyle` vs `Race` discipline; (3) add per-heading `ORDER` to MTB, BMX, Snowboard `facets.py` (demoting `Condition` to last). | `sports/mtb/*`, `sports/bmx/*`, tests | Brings MTB & BMX technical completeness to specialist-retailer parity |

### Lane 3 — Codex (Automated Regression Suites, Browser Verification & Performance Drift)

| Priority | ID | Task | Files Touched | Impact |
|---|---|---|---|---|
| **P1** | **C-X1** | **Cross-sport filter invariant test suite (Python):** assert for every sport × category in built HTML: (a) zero alphabetical ordering inversions on numeric/range/size facets, (b) every category-scoped facet has `data-for`, (c) `catalogJson.part === technicalCatalog.part` for every URL, (d) zero duplicate gender/normalized chips, (e) zero unescaped HTML entities in titles, (f) zero dimension-token brand pollution. | `test_filter_invariants.py`, `_config.yml` | Prevents every Wave C regression from ever returning |
| **P1** | **C-X2** | **Expanded browser filter matrix & Performance Drift integration (Playwright CI):** add one realistic multi-filter scenario per sport (Skate deck, BMX 21" frame + seat style, MTB 29" tubeless tire, Ski length+waist, Snowboard wide+style) verifying chip-count === matched-row-count, single-chip removal, Clear All, deep-link reload, Back/Forward, Saved Views round-trip, and incorporate `C-A3`'s MTB/Ski multi-filter click-latency scenarios (`ci/bench_filter_latency.cjs`) into the Performance Drift Monitor (`ci/performance_browser.cjs` / `ci/performance_metrics.py`). | `ci/check_sport_filters.cjs`, `ci/browser_plan.cjs`, `ci/performance_browser.cjs`, `ci/performance_metrics.py` | End-to-end 5-sport filter + latency protection on every PR |

---

## 8. Resolution Log

Track every Wave C remediation here as PRs are opened and merged.

| Finding / Task | Lane | Status | PR | Regression Tests | Verification Results |
|---|---|---|---|---|---|
| **C1 / C-A1** Snowboard `All products` `data-for` gating | Antigravity | Merged (`3eccc04`) | [#468](https://github.com/pchoward/ShredDeals/pull/468) | `test_snowboard_all_types.py` (41/41 passing across suite) | Rebuilt Snowboard `All products` sidebar dropped **`4,690 px` → `644 px`** (`14/14` wrappers stamped with `data-for`), zero overflow at `1280px` & `390px`; CI 10/10 green. |
| **C2 (guard), H3, H4 / C-A2** Skate `Helmets` Size, `paintCompare` `.was-price`, authoritative `part` guard | Antigravity | Merged (`48ce87c`) | [#469](https://github.com/pchoward/ShredDeals/pull/469) | `WaveCFrontendFilterFixTests` in `test_sport_facets.py` (46/46 passing) | Chromium verified Skate `Helmets` shows 6 size chips (`XS:8…XXL:4`, clicking `XS` = exact `8`); Ski `170–179 cm` = exact `191` (`Armada ARV 84 Short Skis` blocked) and `85–94 mm` = exact `49`; CI 10/10 green. |
| **H5 / C-A3** MTB & Ski filter click latency optimization + before/after benchmark | Antigravity | Merged | [#470](https://github.com/pchoward/ShredDeals/pull/470) | `test_order_rows_fast_path_matches_compare_sort_exactly` in `test_facet_visibility.py` (63/63 passing); `ci/bench_filter_latency.cjs` | 3-run medians on identical production catalogs: MTB Tires 6-step **`4,919.6 → 1,776.7 ms` (−63.9%, 2.77×)**; Ski Skis 4-step **`2,039.4 → 1,234.6 ms` (−39.5%, 1.65×)**; Snowboard 3-step **`807.9 → 573.8 ms` (−29.0%)**; BMX **`181.3 → 102.8 ms` (−43.3%)**; CI 10/10 green. |
| **M4, L2 / C-A4** Sidebar usability polish (4-col numeric grids, 1-line headings + `?` tooltips, 100%-identical 1-value suppression; desktop + 390px phone) | Antigravity | Ready to merge | [#472](https://github.com/pchoward/ShredDeals/pull/472) | `test_facet_visibility.py` (109/109 passing) + `test_shreddeals_publish.py` (14/14 passing) | Chromium verified across all 5 sports at `1280px` & `390px`: 4-col `6px` rounded-square tiles on dense size facets (`44px` tap targets on phone), 1-line `Waist width`/`Flex`/`DIN` with interactive `?` panel, `MTB Goggles` & `BMX Bikes` 100% single-value suppressed while `Tubeless ready`/`Walk mode`/`BOA` stay open. |
| **C2 (data), H1, H2, M2 (gender) / C-C1** 11 A–Z facet orders, BMX `Seat Style`, Ski `Short Skis` & `"Women's"` | Claude | Merged | [#478](https://github.com/pchoward/ShredDeals/pull/478) | See the PR | — |
| **C3 / C-C2** Snowboard Protection/Helmets/Gloves & Goggles parity | Claude | Merged | [#479](https://github.com/pchoward/ShredDeals/pull/479), [#501](https://github.com/pchoward/ShredDeals/pull/501) | See the PRs | — |
| **H7, M1, M2, M3 / C-C3** Ski/Snowboard/Skate retailer coverage, Poles length, Gear West bleed, Skate brands/Helmets/Bearings | Claude | Merged (Skate, Ski) | [#483](https://github.com/pchoward/ShredDeals/pull/483), [#485](https://github.com/pchoward/ShredDeals/pull/485), [#489](https://github.com/pchoward/ShredDeals/pull/489) | See the PRs | Store coverage that needs a store's own pages read again stays with the next scrapes. |
| **H6, M4 (MTB ORDER), M5 (MTB) / C-C4, part 1** MTB bar clamp, stem length, seatpost diameter, dropper travel, tire compound, rotor mount, caliper pistons, shock size; rotor adapters out of Rotor diameter; MTB per-heading `ORDER` | Claude | Merged | [#521](https://github.com/pchoward/ShredDeals/pull/521) | `test_mtb_title_specs.py` (10), `test_ski_filter_order.py` | Read from titles at page build for every store. On 2026-12-14 data: clamp 105/174 bars and stems, seatpost diameter 49/115, stem length 22/87, dropper travel 5/56, compound 357/1,180 tires, rotor mount 26/62, pistons 54/138 brakes, shock size 21/30. Chromium: `mtb_clamp=35` 46, `mtb_compound=MaxxGrip` 101, `mtb_pistons=4-piston` 36, no page errors; C-X2 journeys 5/5. |
| **H7 (BMX), M4 (BMX, Snowboard ORDER), M5 (BMX) / C-C4, part 2** BMX specs, Freestyle/Race discipline, BMX and Snowboard `ORDER` | Claude | Merged | [#523](https://github.com/pchoward/ShredDeals/pull/523) (opened as #522) | `test_bmx_title_specs.py` (8), `test_ski_filter_order.py`, `ci/audit_sports.cjs` rank check | Title specs at page build for every BMX store (`sports/bmx/specs.py` `title_specs`): crank length, bar rise, stem reach, plus Dan's tire/sprocket/hub readers. Discipline (`bmx_discipline`) is Race only where the title says so (race/racing outside brand names, Junior to Pro XXL classes, 1-1/8" and 1-3/8" race widths); 66 listings on 2026-12-14 data, Freestyle never stated. Store gaps (tire width at Albe's/Source, crank length, bar rise, driver) stay: those titles and variants don't state them, and store pages can't be read from this sandbox. `ORDER` for BMX and Snowboard; page.js reads ranks of headings with spaces ("Wheels & Hubs"). Chromium: Wheels & Hubs and Snowboard Boots/Bindings ordered; `bmx_discipline=Race` 22 Wheels & Hubs, 21 Frames & Forks; no page errors. |
| **C-X1** Cross-sport filter invariant test suite | Codex | Merged | [#515](https://github.com/pchoward/ShredDeals/pull/515) | `test_filter_invariants.py` | See `docs/release-1.0-plan.md` verification record. |
| **C-X2** 5-sport browser filter matrix + Performance Drift multi-filter scenarios | Codex | Merged | [#518](https://github.com/pchoward/ShredDeals/pull/518) | `ci/check_sport_filters.cjs` | 5/5 journeys; see `docs/release-1.0-plan.md`. |
