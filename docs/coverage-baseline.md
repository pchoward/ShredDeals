# Data coverage baseline

Written by `coverage_baseline.py` from the built site. Filled = listings with a value for that filter, of the listings the filter applies to. Missing values are never inferred.

Every deploy (`deploy-pages.yml`) compares its build with `docs/coverage-baseline.json` and warns, without blocking, when a sport loses a quarter of its listings, a store with 10+ listings vanishes, a filter loses 10 points or a store loses 25 points on a filter (groups under 20 listings are not judged). Re-record after an accepted change: `python ci/build_site.py /tmp/site && python coverage_baseline.py /tmp/site --write docs/coverage-baseline.json --markdown docs/coverage-baseline.md`.

| Sport | Listings | Stores | Brands | Data from |
|---|---:|---:|---:|---|
| skate | 2,139 | 16 | 204 | 2026-12-15T07:00:09+00:00 |
| ski | 5,442 | 31 | 221 | 2026-12-15T15:50:48+00:00 |
| snowboard | 2,615 | 26 | 197 | 2026-12-15T12:03:27+00:00 |
| mtb | 6,632 | 30 | 277 | 2026-12-15T16:03:10+00:00 |
| bmx | 963 | 27 | 137 | 2026-12-15T17:26:19+00:00 |

Promo offers live: 9 from 6 stores (promos.json, 2026-12-15). By sport: bmx 6, mtb 4, skate 3. By source: email 6, store page 3. Offers come and go daily, so promo counts are recorded but not checked; `docs/promo-health.md` monitors the promo pipeline itself.

## skate

Headings: Apparel 642, Decks 614, Completes 298, Sneakers 155, Trucks 108, Wheels 81, Accessories 79, Packs 61, Protection 60, Bearings 23, Helmets 18.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Type (`apparel_type`) | Apparel | 642/642 | 100.0% |
| Gender (`apparel_gender`) | Apparel | 262/642 | 40.8% |
| Size (`apparel_size`) | Apparel | 568/642 | 88.5% |
| Shoe size (`Sneakers:shoesize`) | Sneakers | 117/155 | 75.5% |
| Deck width (`Decks:width`) | Decks | 597/614 | 97.2% |
| Deck length (`Decks:length`) | Decks | 197/614 | 32.1% |
| Wheelbase (`Decks:wheelbase`) | Decks | 305/614 | 49.7% |
| Deck shape (`Decks:deckshape`) | Decks | 38/614 | 6.2% |
| Deck color (`Decks:deckcolor`) | Decks | 69/614 | 11.2% |
| Protection type (`Protection:prottype`) | Protection | 60/60 | 100.0% |
| Size (`Protection:protsize`) | Protection | 38/60 | 63.3% |
| Fits deck (`Trucks:truckfit`) | Trucks | 108/108 | 100.0% |
| Truck size (`Trucks:trucksize`) | Trucks | 73/108 | 67.6% |
| Truck height (`Trucks:truckheight`) | Trucks | 25/108 | 23.1% |
| Construction (`Trucks:construction`) | Trucks | 43/108 | 39.8% |
| Pack type (`Packs:packtype`) | Packs | 61/61 | 100.0% |
| Pack size (`Packs:packsize`) | Packs | 2/61 | 3.3% |
| Diameter (`Wheels:diameter`) | Wheels | 75/81 | 92.6% |
| Durometer (`Wheels:duro`) | Wheels | 80/81 | 98.8% |
| Wheel shape (`Wheels:shape`) | Wheels | 23/81 | 28.4% |
| Wheel color (`Wheels:wheelcolor`) | Wheels | 24/81 | 29.6% |
| Size (`Helmets:protsize`) | Helmets | 10/18 | 55.6% |
| Certification (`Helmets:helmetcert`) | Helmets | 4/18 | 22.2% |
| Rotational protection (`Helmets:helmetrot`) | Helmets | 2/18 | 11.1% |
| Bearing type (`Bearings:bearingtype`) | Bearings | 22/23 | 95.7% |

Largest store gaps (0% filled on 10+ listings): Zumiez Wheelbase 0/245; Zumiez Deck length 0/245; Sourceboards Deck length 0/54; Tactics Deck length 0/42; Deathgear Deck length 0/40; Tactics Shoe size 0/29; SkateWarehouse Truck size 0/13; NHS Wheel shape 0/13.

## ski

Headings: Apparel 2,039, Boots 1,356, Skis 1,019, Bindings 287, Helmets 280, Goggles 221, Poles 105, Protection 72, Backpacks 62, Packs 1.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Condition (`condition`) | Skis, Boots, Bindings | 12/2,627 | 0.5% |
| Type (`ski_type`) | Skis, Boots, Bindings | 582/2,627 | 22.2% |
| Ski length (`length`) | Skis | 616/1,000 | 61.6% |
| Pole length (`pole_length`) | Poles | 73/94 | 77.7% |
| Waist width (stated or model number) (`waist`) | Skis | 729/1,000 | 72.9% |
| Turn radius (`radius`) | Skis | 73/1,000 | 7.3% |
| Rocker profile (`rocker`) | Skis | 238/1,000 | 23.8% |
| Bindings (`bindings`) | Skis | 395/1,000 | 39.5% |
| Boot size (Mondo) (`mondo`) | Boots | 895/1,344 | 66.6% |
| Flex (stated or model number) (`flex`) | Boots | 1,137/1,344 | 84.6% |
| Last width (`last`) | Boots | 680/1,344 | 50.6% |
| Binding compatibility (`sole`) | Boots, Bindings | 803/1,627 | 49.4% |
| DIN (stated or model number) (`din`) | Bindings | 247/283 | 87.3% |
| Brake width (`brake`) | Bindings | 129/283 | 45.6% |
| Walk mode (`walk`) | Boots | 115/1,344 | 8.6% |
| Closure (`closure`) | Boots | 331/1,344 | 24.6% |
| Frame size (`goggle_size`) | Goggles | 63/221 | 28.5% |
| Fit (`goggle_fit`) | Goggles | 36/221 | 16.3% |
| Lens (`goggle_lens`) | Goggles | 36/221 | 16.3% |
| Lens shape (`lens_shape`) | Goggles | 85/221 | 38.5% |
| Helmet shell (`helmet_shell`) | Helmets | 130/273 | 47.6% |
| Ability level (`ability`) | Skis, Boots, Bindings | 542/2,627 | 20.6% |
| Gender (`gender`) | all | 4,039/5,370 | 75.2% |
| Protects (`protects`) | Helmets, Protection, Gloves | 327/327 | 100.0% |
| Helmet type (`helmet_style`) | Helmets, Protection, Gloves | 273/327 | 83.5% |
| Certification (`certification`) | Helmets, Protection, Gloves | 47/327 | 14.4% |
| Rotational protection (`rotational`) | Helmets, Protection, Gloves | 182/327 | 55.7% |
| Size (`prot_size`) | Helmets, Protection, Gloves | 288/327 | 88.1% |
| Age (`age`) | Helmets, Protection, Gloves | 327/327 | 100.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 62/62 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 41/62 | 66.1% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 13/62 | 21.0% |
| Apparel type (`apparel_type`) | Apparel | 2,039/2,039 | 100.0% |
| Apparel size (`apparel_size`) | Apparel | 1,023/2,039 | 50.2% |

Largest store gaps (0% filled on 10+ listings): Peter Glenn Type 0/358; Peter Glenn Ability level 0/358; Christy Sports Type 0/180; Christy Sports Ability level 0/180; Peter Glenn Boot size (Mondo) 0/158; The House Type 0/152; The House Ability level 0/152; evo Turn radius 0/142.

## snowboard

Headings: Apparel 1,876, Boots 203, Bindings 153, Snowboards 135, Gloves 69, Protection 64, Backpacks 54, Goggles 36, Helmets 25.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Size (cm) (`board_size`) | Snowboards | 104/135 | 77.0% |
| Width (`board_width`) | Snowboards | 38/135 | 28.1% |
| Gender (`gender`) | Snowboards, Bindings, Boots, Helmets, Goggles, Gloves, Protection, Backpacks, Packs | 452/723 | 62.5% |
| Ride style (`ride_style`) | Snowboards, Bindings, Boots | 118/491 | 24.0% |
| Ability level (`ability`) | Snowboards | 29/135 | 21.5% |
| Profile (`profile`) | Snowboards | 33/135 | 24.4% |
| Shape (`shape`) | Snowboards | 40/135 | 29.6% |
| Flex (`flex`) | Snowboards, Bindings, Boots | 91/491 | 18.5% |
| Binding size (`binding_size`) | Bindings | 124/153 | 81.0% |
| Binding type (`binding_type`) | Bindings | 153/153 | 100.0% |
| Boot size (US) (`boot_size`) | Boots | 136/203 | 67.0% |
| Lacing (`lacing`) | Boots | 145/203 | 71.4% |
| Frame size (`goggle_size`) | Goggles | 5/36 | 13.9% |
| Fit (`goggle_fit`) | Goggles | 2/36 | 5.6% |
| Lens (`goggle_lens`) | Goggles | 5/36 | 13.9% |
| Protects (`protects`) | Helmets, Protection, Gloves | 142/142 | 100.0% |
| Helmet type (`helmet_style`) | Helmets, Protection, Gloves | 3/142 | 2.1% |
| Certification (`certification`) | Helmets, Protection, Gloves | 17/142 | 12.0% |
| Rotational protection (`rotational`) | Helmets, Protection, Gloves | 18/142 | 12.7% |
| Size (`prot_size`) | Helmets, Protection, Gloves | 45/142 | 31.7% |
| Age (`age`) | Helmets, Protection, Gloves | 142/142 | 100.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 54/54 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 39/54 | 72.2% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 12/54 | 22.2% |
| Apparel type (`apparel_type`) | Apparel | 1,876/1,876 | 100.0% |
| Apparel gender (`apparel_gender`) | Apparel | 1,343/1,876 | 71.6% |
| Apparel size (`apparel_size`) | Apparel | 1,196/1,876 | 63.8% |

Largest store gaps (0% filled on 10+ listings): Skipro Flex 0/199; Aspen Ski and Board Ride style 0/74; Aspen Ski and Board Flex 0/74; Peter Glenn Size 0/54; Peter Glenn Certification 0/54; Peter Glenn Ride style 0/52; Peter Glenn Flex 0/52; Tactics Rotational protection 0/42.

## mtb

Headings: Apparel 1,314, Tires 1,213, Drivetrain 915, Cockpit 756, Brakes 423, Wheels 410, Bikes 277, Helmets 253, Protection 234, Suspension 233, Pedals 170, Tools & Care 140, Gloves 131, Packs & Hydration 72, Frames 51, Goggles 36, Forks & Shocks 4.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Type (`kind`) | Suspension, Wheels, Tires, Drivetrain, Brakes, Cockpit | 3,920/3,920 | 100.0% |
| Condition (`condition`) | all | 16/6,568 | 0.2% |
| Motor (`power`) | Bikes, Frames | 319/327 | 97.6% |
| Suspension (`suspension`) | Bikes, Frames | 178/327 | 54.4% |
| Frame material (`frame_material`) | Bikes, Frames | 200/327 | 61.2% |
| Wheel size (in) (`wheel_size`) | Bikes, Frames, Forks & Shocks, Suspension, Wheels, Tires | 1,436/2,172 | 66.1% |
| Suspension travel (mm) (`travel_mm`) | Bikes, Frames, Forks & Shocks, Suspension | 105/560 | 18.8% |
| Frame size (`frame_size`) | Bikes, Frames | 286/327 | 87.5% |
| Tire width (in) (`tire_width`) | Tires | 999/1,206 | 82.8% |
| Axle / spacing (`axle`) | Frames, Forks & Shocks, Suspension, Wheels | 23/690 | 3.3% |
| Rotor diameter (mm) (`rotor_mm`) | Brakes | 26/420 | 6.2% |
| Speed (`speed`) | Drivetrain, Bikes | 543/1,185 | 45.8% |
| Casing (`casing`) | Tires | 611/1,206 | 50.7% |
| Tubeless (`tubeless`) | Tires | 646/1,206 | 53.6% |
| Pedal type (`pedal_type`) | Pedals | 139/144 | 96.5% |
| Material (`pedal_material`) | Pedals | 39/144 | 27.1% |
| Thread (`pedal_thread`) | Pedals | 23/144 | 16.0% |
| Riding type (`riding_type`) | all | 7/6,568 | 0.1% |
| Bar clamp (mm) (`clamp_mm`) | Cockpit | 105/746 | 14.1% |
| Stem length (mm) (`stem_length_mm`) | Cockpit | 22/746 | 2.9% |
| Seatpost diameter (mm) (`post_diameter_mm`) | Cockpit | 49/746 | 6.6% |
| Dropper travel (mm) (`dropper_travel_mm`) | Cockpit | 2/746 | 0.3% |
| Rubber compound (`compound`) | Tires | 484/1,206 | 40.1% |
| Rotor mount (`rotor_mount`) | Brakes | 28/420 | 6.7% |
| Caliper pistons (`pistons`) | Brakes | 54/420 | 12.9% |
| Shock size (eye × stroke, mm) (`shock_size`) | Suspension | 20/233 | 8.6% |
| Protects (`protects`) | Protection, Helmets, Goggles, Gloves | 612/651 | 94.0% |
| Helmet type (`helmet_style`) | Protection, Helmets, Goggles, Gloves | 189/651 | 29.0% |
| Certification (`certification`) | Protection, Helmets, Goggles, Gloves | 233/651 | 35.8% |
| Rotational protection (`rotational`) | Protection, Helmets, Goggles, Gloves | 173/651 | 26.6% |
| Size (`prot_size`) | Protection, Helmets, Goggles, Gloves | 549/651 | 84.3% |
| Age (`age`) | Protection, Helmets, Goggles, Gloves | 612/651 | 94.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 72/72 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 42/72 | 58.3% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 37/72 | 51.4% |
| Apparel type (`apparel_type`) | Apparel | 1,314/1,314 | 100.0% |
| Gender (`apparel_gender`) | Apparel, Gloves, Helmets, Protection, Packs & Hydration, Packs | 1,283/2,001 | 64.1% |
| Apparel size (`apparel_size`) | Apparel | 1,193/1,314 | 90.8% |

Largest store gaps (0% filled on 10+ listings): Bike Mart Caliper pistons 0/114; Universal Cycles Seatpost diameter (mm) 0/86; Cambria Rotational protection 0/74; Cambria Helmet type 0/74; Universal Cycles Suspension travel (mm) 0/65; evo Rotor diameter (mm) 0/60; Universal Cycles Shock size (eye × stroke, mm) 0/58; Cambria Rotor mount 0/51.

## bmx

Headings: Protection 193, Wheels & Hubs 193, Helmets 73, Drivetrain 68, Frames & Forks 68, Seats & Posts 68, Backpacks 61, Tires & Tubes 57, Bars & Steering 54, Gloves 47, Apparel 27, Bikes 24, Brakes 12, Tools & Care 12, Goggles 6.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Type (`kind`) | all | 825/963 | 85.7% |
| Wheel size (in) (`wheel_size`) | Bikes, Frames & Forks, Wheels, Tires, Wheels & Hubs, Tires & Tubes | 127/342 | 37.1% |
| Hub Type (`hub_type`) | Bikes, Wheels, Wheel Parts, Wheels & Hubs | 52/217 | 24.0% |
| Toptube Length (`top_tube`) | Bikes, Frames & Forks | 28/92 | 30.4% |
| Drive Side (`drive_side`) | Bikes, Wheels, Wheel Parts, Wheels & Hubs, Drivetrain | 54/285 | 18.9% |
| Bar Rise (`bar_rise`) | Type Handlebars | 5/7 | 71.4% |
| Crank Length (`crank_length`) | Type Cranks | 3/3 | 100.0% |
| Sprocket Teeth (`teeth`) | Type Sprockets | 23/26 | 88.5% |
| Tire Width (`tire_width`) | Type Tires | 31/33 | 93.9% |
| Holes (`hub_holes`) | Type Front Wheels, Hubs, Rear Wheels, Wheels, Wheelsets | 28/87 | 32.2% |
| Driver (`driver`) | Type Complete Bikes, Hubs, Rear Wheels, Wheels, Wheelsets | 27/95 | 28.4% |
| Seat Style (`seat_style`) | Type Seat Posts, Seats | 42/63 | 66.7% |
| Stem Type (`stem_type`) | Type Stems | 4/6 | 66.7% |
| Stem Reach (`stem_reach`) | Type Stems | 2/6 | 33.3% |
| Fork Offset (`fork_offset`) | Type Forks | 8/24 | 33.3% |
| Axle (`axle`) | Bikes, Frames & Forks, Wheels, Wheel Parts, Wheels & Hubs | 31/285 | 10.9% |
| Discipline (`discipline`) | Bikes, Frames & Forks, Steering, Bars & Steering, Drivetrain, Wheels, Wheel Parts, Wheels & Hubs, Tires, Tires & Tubes, Seating, Seats & Posts, Braking, Brakes | 66/544 | 12.1% |
| Material (`material`) | all | 50/963 | 5.2% |
| Color (`color`) | all | 480/963 | 49.8% |
| Protects (`protects`) | Protection, Helmets, Goggles, Gloves | 319/319 | 100.0% |
| Helmet type (`helmet_style`) | Protection, Helmets, Goggles, Gloves | 65/319 | 20.4% |
| Certification (`certification`) | Protection, Helmets, Goggles, Gloves | 126/319 | 39.5% |
| Rotational protection (`rotational`) | Protection, Helmets, Goggles, Gloves | 30/319 | 9.4% |
| Size (`prot_size`) | Protection, Helmets, Goggles, Gloves | 225/319 | 70.5% |
| Age (`age`) | Protection, Helmets, Goggles, Gloves | 319/319 | 100.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 61/61 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 2/61 | 3.3% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 6/61 | 9.8% |
| Apparel type (`apparel_type`) | Apparel | 27/27 | 100.0% |
| Gender (`apparel_gender`) | Apparel, Protection, Helmets, Gloves | 91/340 | 26.8% |
| Apparel size (`apparel_size`) | Apparel | 20/27 | 74.1% |

Largest store gaps (0% filled on 10+ listings): Zumiez Material 0/42; Zumiez Type 0/42; Zumiez Color 0/42; Source BMX US Rotational protection 0/38; Source BMX US Helmet type 0/38; Source BMX US Certification 0/38; Albe's BMX Holes 0/32; Haro Discipline 0/26.
