# Data coverage baseline

Written by `coverage_baseline.py` from the built site. Filled = listings with a value for that filter, of the listings the filter applies to. Missing values are never inferred.

Every deploy (`deploy-pages.yml`) compares its build with `docs/coverage-baseline.json` and warns, without blocking, when a sport loses a quarter of its listings, a store with 10+ listings vanishes, a filter loses 10 points or a store loses 25 points on a filter (groups under 20 listings are not judged). Re-record after an accepted change: `python ci/build_site.py /tmp/site && python coverage_baseline.py /tmp/site --write docs/coverage-baseline.json --markdown docs/coverage-baseline.md`.

| Sport | Listings | Stores | Brands | Data from |
|---|---:|---:|---:|---|
| skate | 2,139 | 16 | 204 | 2026-12-15T07:00:09+00:00 |
| ski | 5,379 | 31 | 218 | 2026-12-14T14:19:27+00:00 |
| snowboard | 2,609 | 26 | 195 | 2026-12-15T12:03:27+00:00 |
| mtb | 6,585 | 30 | 276 | 2026-12-14T14:31:13+00:00 |
| bmx | 964 | 27 | 137 | 2026-12-14T14:08:33+00:00 |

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

Headings: Apparel 2,039, Boots 1,345, Skis 998, Bindings 284, Helmets 275, Goggles 220, Poles 95, Protection 65, Backpacks 58.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Condition (`condition`) | Skis, Boots, Bindings | 11/2,618 | 0.4% |
| Type (`ski_type`) | Skis, Boots, Bindings | 585/2,618 | 22.3% |
| Ski length (`length`) | Skis | 613/991 | 61.9% |
| Pole length (`pole_length`) | Poles | 68/84 | 81.0% |
| Waist width (stated or model number) (`waist`) | Skis | 728/991 | 73.5% |
| Turn radius (`radius`) | Skis | 73/991 | 7.4% |
| Rocker profile (`rocker`) | Skis | 240/991 | 24.2% |
| Bindings (`bindings`) | Skis | 390/991 | 39.4% |
| Boot size (Mondo) (`mondo`) | Boots | 892/1,344 | 66.4% |
| Flex (stated or model number) (`flex`) | Boots | 1,138/1,344 | 84.7% |
| Last width (`last`) | Boots | 677/1,344 | 50.4% |
| Binding compatibility (`sole`) | Boots, Bindings | 805/1,627 | 49.5% |
| DIN (stated or model number) (`din`) | Bindings | 247/283 | 87.3% |
| Brake width (`brake`) | Bindings | 131/283 | 46.3% |
| Walk mode (`walk`) | Boots | 114/1,344 | 8.5% |
| Closure (`closure`) | Boots | 333/1,344 | 24.8% |
| Frame size (`goggle_size`) | Goggles | 63/220 | 28.6% |
| Fit (`goggle_fit`) | Goggles | 37/220 | 16.8% |
| Lens (`goggle_lens`) | Goggles | 36/220 | 16.4% |
| Lens shape (`lens_shape`) | Goggles | 85/220 | 38.6% |
| Helmet shell (`helmet_shell`) | Helmets | 128/275 | 46.5% |
| Ability level (`ability`) | Skis, Boots, Bindings | 545/2,618 | 20.8% |
| Gender (`gender`) | all | 4,039/5,345 | 75.6% |
| Protects (`protects`) | Helmets, Protection, Gloves | 326/326 | 100.0% |
| Helmet type (`helmet_style`) | Helmets, Protection, Gloves | 275/326 | 84.4% |
| Certification (`certification`) | Helmets, Protection, Gloves | 45/326 | 13.8% |
| Rotational protection (`rotational`) | Helmets, Protection, Gloves | 182/326 | 55.8% |
| Size (`prot_size`) | Helmets, Protection, Gloves | 285/326 | 87.4% |
| Age (`age`) | Helmets, Protection, Gloves | 326/326 | 100.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 58/58 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 41/58 | 70.7% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 11/58 | 19.0% |
| Apparel type (`apparel_type`) | Apparel | 2,039/2,039 | 100.0% |
| Apparel size (`apparel_size`) | Apparel | 1,023/2,039 | 50.2% |

Largest store gaps (0% filled on 10+ listings): Peter Glenn Type 0/358; Peter Glenn Ability level 0/358; Christy Sports Type 0/182; Christy Sports Ability level 0/182; Peter Glenn Boot size (Mondo) 0/159; The House Type 0/142; The House Ability level 0/142; evo Turn radius 0/137.

## snowboard

Headings: Apparel 1,876, Boots 203, Bindings 153, Snowboards 135, Gloves 69, Protection 63, Backpacks 49, Goggles 36, Helmets 25.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Size (cm) (`board_size`) | Snowboards | 104/135 | 77.0% |
| Width (`board_width`) | Snowboards | 38/135 | 28.1% |
| Gender (`gender`) | Snowboards, Bindings, Boots, Helmets, Goggles, Gloves, Protection, Backpacks, Packs | 451/717 | 62.9% |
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
| Protects (`protects`) | Helmets, Protection, Gloves | 141/141 | 100.0% |
| Helmet type (`helmet_style`) | Helmets, Protection, Gloves | 3/141 | 2.1% |
| Certification (`certification`) | Helmets, Protection, Gloves | 16/141 | 11.3% |
| Rotational protection (`rotational`) | Helmets, Protection, Gloves | 18/141 | 12.8% |
| Size (`prot_size`) | Helmets, Protection, Gloves | 44/141 | 31.2% |
| Age (`age`) | Helmets, Protection, Gloves | 141/141 | 100.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 49/49 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 38/49 | 77.6% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 10/49 | 20.4% |
| Apparel type (`apparel_type`) | Apparel | 1,876/1,876 | 100.0% |
| Apparel gender (`apparel_gender`) | Apparel | 1,343/1,876 | 71.6% |
| Apparel size (`apparel_size`) | Apparel | 1,196/1,876 | 63.8% |

Largest store gaps (0% filled on 10+ listings): Skipro Flex 0/199; Aspen Ski and Board Ride style 0/74; Aspen Ski and Board Flex 0/74; Peter Glenn Size 0/54; Peter Glenn Certification 0/54; Peter Glenn Ride style 0/52; Peter Glenn Flex 0/52; Tactics Rotational protection 0/42.

## mtb

Headings: Apparel 1,314, Tires 1,194, Drivetrain 907, Cockpit 752, Brakes 418, Wheels 409, Bikes 277, Helmets 252, Suspension 236, Protection 230, Pedals 170, Tools & Care 140, Gloves 131, Packs & Hydration 67, Frames 51, Goggles 37.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Type (`kind`) | Suspension, Wheels, Tires, Drivetrain, Brakes, Cockpit | 3,916/3,916 | 100.0% |
| Condition (`condition`) | all | 16/6,585 | 0.2% |
| Motor (`power`) | Bikes, Frames | 320/328 | 97.6% |
| Suspension (`suspension`) | Bikes, Frames | 179/328 | 54.6% |
| Frame material (`frame_material`) | Bikes, Frames | 201/328 | 61.3% |
| Wheel size (in) (`wheel_size`) | Bikes, Frames, Forks & Shocks, Suspension, Wheels, Tires | 1,430/2,167 | 66.0% |
| Suspension travel (mm) (`travel_mm`) | Bikes, Frames, Forks & Shocks, Suspension | 107/564 | 19.0% |
| Frame size (`frame_size`) | Bikes, Frames | 287/328 | 87.5% |
| Tire width (in) (`tire_width`) | Tires | 989/1,194 | 82.8% |
| Axle / spacing (`axle`) | Frames, Forks & Shocks, Suspension, Wheels | 23/696 | 3.3% |
| Rotor diameter (mm) (`rotor_mm`) | Brakes | 24/418 | 5.7% |
| Speed (`speed`) | Drivetrain, Bikes | 546/1,184 | 46.1% |
| Casing (`casing`) | Tires | 608/1,194 | 50.9% |
| Tubeless (`tubeless`) | Tires | 644/1,194 | 53.9% |
| Pedal type (`pedal_type`) | Pedals | 165/170 | 97.1% |
| Material (`pedal_material`) | Pedals | 57/170 | 33.5% |
| Thread (`pedal_thread`) | Pedals | 23/170 | 13.5% |
| Riding type (`riding_type`) | all | 7/6,585 | 0.1% |
| Bar clamp (mm) (`clamp_mm`) | Cockpit | 105/752 | 14.0% |
| Stem length (mm) (`stem_length_mm`) | Cockpit | 22/752 | 2.9% |
| Seatpost diameter (mm) (`post_diameter_mm`) | Cockpit | 49/752 | 6.5% |
| Dropper travel (mm) (`dropper_travel_mm`) | Cockpit | 5/752 | 0.7% |
| Rubber compound (`compound`) | Tires | 480/1,194 | 40.2% |
| Rotor mount (`rotor_mount`) | Brakes | 26/418 | 6.2% |
| Caliper pistons (`pistons`) | Brakes | 54/418 | 12.9% |
| Shock size (eye × stroke, mm) (`shock_size`) | Suspension | 21/236 | 8.9% |
| Protects (`protects`) | Protection, Helmets, Goggles, Gloves | 611/650 | 94.0% |
| Helmet type (`helmet_style`) | Protection, Helmets, Goggles, Gloves | 189/650 | 29.1% |
| Certification (`certification`) | Protection, Helmets, Goggles, Gloves | 235/650 | 36.2% |
| Rotational protection (`rotational`) | Protection, Helmets, Goggles, Gloves | 172/650 | 26.5% |
| Size (`prot_size`) | Protection, Helmets, Goggles, Gloves | 547/650 | 84.2% |
| Age (`age`) | Protection, Helmets, Goggles, Gloves | 611/650 | 94.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 67/67 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 41/67 | 61.2% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 35/67 | 52.2% |
| Apparel type (`apparel_type`) | Apparel | 1,314/1,314 | 100.0% |
| Gender (`apparel_gender`) | Apparel, Gloves, Helmets, Protection, Packs & Hydration, Packs | 1,282/1,994 | 64.3% |
| Apparel size (`apparel_size`) | Apparel | 1,193/1,314 | 90.8% |

Largest store gaps (0% filled on 10+ listings): Bike Mart Caliper pistons 0/112; Universal Cycles Seatpost diameter (mm) 0/86; Cambria Rotational protection 0/75; Cambria Helmet type 0/75; Universal Cycles Suspension travel (mm) 0/65; evo Rotor diameter (mm) 0/60; Universal Cycles Shock size (eye × stroke, mm) 0/58; Cambria Rotor mount 0/51.

## bmx

Headings: Wheels & Hubs 196, Protection 194, Helmets 76, Drivetrain 67, Frames & Forks 67, Seats & Posts 65, Backpacks 61, Tires & Tubes 56, Bars & Steering 54, Gloves 47, Apparel 27, Bikes 24, Brakes 12, Tools & Care 12, Goggles 6.

| Filter | Applies to | Filled | % |
|---|---|---:|---:|
| Type (`kind`) | all | 827/964 | 85.8% |
| Wheel size (in) (`wheel_size`) | Bikes, Frames & Forks, Wheels, Tires, Wheels & Hubs, Tires & Tubes | 128/343 | 37.3% |
| Hub Type (`hub_type`) | Bikes, Wheels, Wheel Parts, Wheels & Hubs | 54/220 | 24.5% |
| Toptube Length (`top_tube`) | Bikes, Frames & Forks | 29/91 | 31.9% |
| Drive Side (`drive_side`) | Bikes, Wheels, Wheel Parts, Wheels & Hubs, Drivetrain | 55/287 | 19.2% |
| Bar Rise (`bar_rise`) | Steering, Bars & Steering | 2/54 | 3.7% |
| Sprocket Teeth (`teeth`) | Drivetrain | 23/67 | 34.3% |
| Tire Width (`tire_width`) | Tires, Tires & Tubes | 13/56 | 23.2% |
| Holes (`hub_holes`) | Wheels, Wheel Parts, Wheels & Hubs | 29/196 | 14.8% |
| Driver (`driver`) | Bikes, Wheels, Wheel Parts, Wheels & Hubs | 12/220 | 5.5% |
| Seat Style (`seat_style`) | Seating, Seats & Posts | 39/65 | 60.0% |
| Stem Type (`stem_type`) | Steering, Bars & Steering | 4/54 | 7.4% |
| Stem Reach (`stem_reach`) | Steering, Bars & Steering | 2/54 | 3.7% |
| Fork Offset (`fork_offset`) | Frames & Forks | 7/67 | 10.4% |
| Axle (`axle`) | Bikes, Frames & Forks, Wheels, Wheel Parts, Wheels & Hubs | 30/287 | 10.5% |
| Discipline (`discipline`) | Bikes, Frames & Forks, Steering, Bars & Steering, Drivetrain, Wheels, Wheel Parts, Wheels & Hubs, Tires, Tires & Tubes, Seating, Seats & Posts, Braking, Brakes | 66/541 | 12.2% |
| Material (`material`) | all | 49/964 | 5.1% |
| Color (`color`) | all | 480/964 | 49.8% |
| Protects (`protects`) | Protection, Helmets, Goggles, Gloves | 323/323 | 100.0% |
| Helmet type (`helmet_style`) | Protection, Helmets, Goggles, Gloves | 68/323 | 21.1% |
| Certification (`certification`) | Protection, Helmets, Goggles, Gloves | 128/323 | 39.6% |
| Rotational protection (`rotational`) | Protection, Helmets, Goggles, Gloves | 32/323 | 9.9% |
| Size (`prot_size`) | Protection, Helmets, Goggles, Gloves | 228/323 | 70.6% |
| Age (`age`) | Protection, Helmets, Goggles, Gloves | 323/323 | 100.0% |
| Pack type (`pack_type`) | Packs, Backpacks, Packs & Hydration | 61/61 | 100.0% |
| Size (liters) (`pack_volume`) | Packs, Backpacks, Packs & Hydration | 2/61 | 3.3% |
| Features (`pack_features`) | Packs, Backpacks, Packs & Hydration | 6/61 | 9.8% |
| Apparel type (`apparel_type`) | Apparel | 27/27 | 100.0% |
| Gender (`apparel_gender`) | Apparel, Protection, Helmets, Gloves | 92/344 | 26.7% |
| Apparel size (`apparel_size`) | Apparel | 20/27 | 74.1% |

Largest store gaps (0% filled on 10+ listings): Albe's BMX Holes 0/44; Zumiez Material 0/42; Zumiez Type 0/42; Zumiez Color 0/42; Source BMX US Rotational protection 0/39; Source BMX US Helmet type 0/39; Source BMX US Certification 0/39; Haro Discipline 0/26.
