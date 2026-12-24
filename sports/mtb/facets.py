"""MTB-owned specification field definitions; rendering is shared."""
from sports import apparel, footwear, packs, protection

from sports.mtb import kinds

FIELDS = (
    # Type inside each parts heading: the thing itself, then its parts
    # (owner, 2026-11-26: how Powers, Source and Circuit file spares).
    {"key": "kind", "label": "Type", "param": "mtb_type",
     "categories": ("Suspension", "Wheels", "Tires", "Drivetrain", "Brakes", "Cockpit"), "order": list(kinds.VALUES),
     # Each heading opens on these; parts and spares are one tap away (owner, 2026-11-29).
     "main": list(kinds.MAIN_VALUES)},
    {"key": "condition", "label": "Condition", "param": "mtb_condition", "categories": ()},  # Demo (2026-11-12)
    # E-MTB or Regular (owner, 2026-11-21), first among the bike filters.
    {"key": "power", "label": "Motor", "param": "mtb_motor", "categories": ("Bikes", "Frames")},
    # Evo-style bike filters (owner, 2026-11-21).
    {"key": "suspension", "label": "Suspension", "param": "mtb_suspension", "categories": ("Bikes", "Frames")},
    {"key": "frame_material", "label": "Frame material", "param": "mtb_material", "categories": ("Bikes", "Frames")},
    {"key": "wheel_size", "label": "Wheel size (in)", "param": "mtb_wheel", "categories": ("Bikes", "Frames", "Forks & Shocks", "Suspension", "Wheels", "Tires")},
    {"key": "travel_mm", "label": "Suspension travel (mm)", "param": "mtb_travel", "categories": ("Bikes", "Frames", "Forks & Shocks", "Suspension")},
    {"key": "frame_size", "label": "Frame size", "param": "mtb_frame", "categories": ("Bikes", "Frames")},
    {"key": "tire_width", "label": "Tire width (in)", "param": "mtb_tirewidth", "categories": ("Tires",)},
    {"key": "axle", "label": "Axle / spacing", "param": "mtb_axle", "categories": ("Frames", "Forks & Shocks", "Suspension", "Wheels")},
    {"key": "rotor_mm", "label": "Rotor diameter (mm)", "param": "mtb_rotor", "categories": ("Brakes",)},
    {"key": "speed", "label": "Speed", "param": "mtb_speed", "categories": ("Drivetrain", "Bikes"),
     "order": ["13-speed", "12-speed", "11-speed", "10-speed", "9-speed", "8-speed", "7-speed"]},
    {"key": "casing", "label": "Casing", "param": "mtb_casing", "categories": ("Tires",)},
    {"key": "tubeless", "label": "Tubeless", "param": "mtb_tubeless", "categories": ("Tires",)},
    # Pedal filters like Jenson's menu (owner, 2026-11-25).
    # Shoes too (1.1): Flat or Clipless (MTB), only where the shoe states it (sports/footwear.py).
    {"key": "pedal_type", "label": "Pedal type", "param": "mtb_pedal", "categories": ("Pedals", footwear.HEADING),
     "order": ["Flat", "Clipless (MTB)", "Hybrid (flat + clip)", "Clipless (road)", "Cleats", "Parts & accessories"]},
    {"key": "pedal_material", "label": "Material", "param": "mtb_pedalmat", "categories": ("Pedals",),
     "order": ["Aluminum", "Composite", "Magnesium", "Titanium"]},
    {"key": "pedal_thread", "label": "Thread", "param": "mtb_pedalthread", "categories": ("Pedals",),
     "order": ['9/16"', '1/2"']},
    {"key": "riding_type", "label": "Riding type", "param": "mtb_ride", "categories": (),
     "order": ["dirt jump", "trail", "enduro", "downhill"],
     "labels": {"dirt jump": "Dirt jump", "trail": "Trail", "enduro": "Enduro", "downhill": "Downhill"}},
    # Wave C C-C4 (docs/wave-c-filter-audit-report.md H6, M5): stated in the
    # title, read for every store at page build (sports/mtb/specs.py title_specs).
    {"key": "clamp_mm", "label": "Bar clamp (mm)", "param": "mtb_clamp", "categories": ("Cockpit",),
     "order": ["31.8", "35", "25.4"]},
    {"key": "stem_length_mm", "label": "Stem length (mm)", "param": "mtb_stemlen", "categories": ("Cockpit",)},
    {"key": "post_diameter_mm", "label": "Seatpost diameter (mm)", "param": "mtb_postdia", "categories": ("Cockpit",)},
    {"key": "dropper_travel_mm", "label": "Dropper travel (mm)", "param": "mtb_dropper", "categories": ("Cockpit",)},
    {"key": "compound", "label": "Rubber compound", "param": "mtb_compound", "categories": ("Tires",)},
    {"key": "rotor_mount", "label": "Rotor mount", "param": "mtb_rotormount", "categories": ("Brakes",),
     "order": ["6-bolt", "Center Lock"]},
    {"key": "pistons", "label": "Caliper pistons", "param": "mtb_pistons", "categories": ("Brakes",),
     "order": ["2-piston", "4-piston"]},
    {"key": "shock_size", "label": "Shock size (eye × stroke, mm)", "param": "mtb_shock", "categories": ("Suspension",)},
) + protection.facet_fields("mtb", ("Protection", "Helmets", "Goggles", "Gloves")) \
  + footwear.facet_fields("mtb") + ({"key": "color", "label": "Color", "param": "mtb_color", "categories": (footwear.HEADING,)},) \
  + packs.facet_fields("mtb") \
  + apparel.facet_fields("mtb", gender_categories=("Apparel", "Gloves", "Helmets", "Protection", "Packs & Hydration", "Packs",
                                                   footwear.HEADING))  # owner, 2026-11-29

# Each heading's filters in shopper order (Wave C C-C4, M4, as Ski does):
# the thing's Type and its core sizes first. Fields a heading doesn't list,
# Condition among them, follow in their built order.
ORDER = {
    # Riding type leads on bikes and frames: Dirt Jump (1.1, owner 2026-12-24).
    "Bikes": ("riding_type", "power", "suspension", "wheel_size", "travel_mm", "frame_size", "frame_material", "speed"),
    "Frames": ("riding_type", "suspension", "wheel_size", "travel_mm", "frame_size", "frame_material", "axle", "power"),
    "Suspension": ("kind", "wheel_size", "travel_mm", "shock_size", "axle", "riding_type"),
    "Wheels": ("kind", "wheel_size", "axle"),
    "Tires": ("kind", "wheel_size", "tire_width", "casing", "compound", "tubeless", "riding_type"),
    "Drivetrain": ("kind", "speed"),
    "Brakes": ("kind", "rotor_mm", "rotor_mount", "pistons"),
    "Cockpit": ("kind", "clamp_mm", "stem_length_mm", "post_diameter_mm", "dropper_travel_mm"),
    "Pedals": ("pedal_type", "pedal_material", "pedal_thread"),
    "Shoes": ("pedal_type", "shoe_size", "apparel_gender", "color"),
}


def rank(key):
    """"Tires:3 Wheels:2": a field's position on each heading that orders
    it, for the sidebar's data-rank (sports/facets.py)."""
    return " ".join(f"{heading}:{keys.index(key) + 1}" for heading, keys in ORDER.items() if key in keys)


# Compatibility for callers on the original MTB branch.
def payload(data):
    import sports
    from sports.facets import payload as build
    return build(data, sports.MTB)
