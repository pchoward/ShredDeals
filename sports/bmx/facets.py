"""BMX UI configuration. Offer extraction is owned by the BMX adapter."""
from sports import apparel, footwear, packs, protection

FIELDS = (
    # "Type" (owner, 2026-11-26: shops say Type, not "Product kind"). The key
    # and the bmx_kind URL parameter stay, so old links keep working.
    {"key": "kind", "label": "Type", "param": "bmx_kind", "categories": (),
     "order": ("Brakes", "Brake Kits", "Brake Levers", "Brake Cables", "Brake Pads", "Brake Parts")},
    {"key": "wheel_size", "label": "Wheel size (in)", "param": "bmx_wheel", "categories": ("Bikes", "Frames & Forks", "Wheels", "Tires", "Wheels & Hubs", "Tires & Tubes")},
    {"key": "condition", "label": "Condition", "param": "bmx_condition", "categories": ()},
    # Dan's Comp-style filters (docs/multi-sport-plan.md section 3; sports/bmx/dans.py).
    {"key": "hub_type", "label": "Hub Type", "param": "bmx_hub", "categories": ("Bikes", "Wheels", "Wheel Parts", "Wheels & Hubs")},
    {"key": "top_tube", "label": "Toptube Length", "param": "bmx_tt", "categories": ("Bikes", "Frames & Forks")},
    {"key": "drive_side", "label": "Drive Side", "param": "bmx_drive",
     "categories": ("Bikes", "Wheels", "Wheel Parts", "Wheels & Hubs", "Drivetrain")},
    {"key": "bar_rise", "label": "Bar Rise", "param": "bmx_rise", "categories": ("Steering", "Bars & Steering")},
    {"key": "crank_length", "label": "Crank Length", "param": "bmx_crank", "categories": ("Drivetrain",)},
    # More Dan's Comp filters (owner, 2026-11-21), each for one kind of part.
    {"key": "teeth", "label": "Sprocket Teeth", "param": "bmx_teeth", "categories": ("Drivetrain",)},
    {"key": "tire_width", "label": "Tire Width", "param": "bmx_tirewidth", "categories": ("Tires", "Tires & Tubes")},
    {"key": "hub_holes", "label": "Holes", "param": "bmx_holes", "categories": ("Wheels", "Wheel Parts", "Wheels & Hubs")},
    {"key": "driver", "label": "Driver", "param": "bmx_driver", "categories": ("Bikes", "Wheels", "Wheel Parts", "Wheels & Hubs")},
    # "Seats & Posts" is the heading's current name (Wave C audit H2: the
    # filter stayed scoped to the old "Seating" and never showed).
    {"key": "seat_style", "label": "Seat Style", "param": "bmx_seat", "categories": ("Seating", "Seats & Posts"),
     "order": ["Pivotal", "Railed", "Tripod"]},
    {"key": "stem_type", "label": "Stem Type", "param": "bmx_stem", "categories": ("Steering", "Bars & Steering"),
     "order": ["Top load", "Front load"]},
    {"key": "stem_reach", "label": "Stem Reach", "param": "bmx_reach", "categories": ("Steering", "Bars & Steering")},
    {"key": "fork_offset", "label": "Fork Offset", "param": "bmx_offset", "categories": ("Frames & Forks",)},
    {"key": "axle", "label": "Axle", "param": "bmx_axle", "categories": ("Bikes", "Frames & Forks", "Wheels", "Wheel Parts", "Wheels & Hubs")},
    # Race or Freestyle, only where the title says so (Wave C M5, C-C4;
    # sports/bmx/specs.py discipline).
    {"key": "discipline", "label": "Discipline", "param": "bmx_discipline",
     "categories": ("Bikes", "Frames & Forks", "Steering", "Bars & Steering", "Drivetrain", "Wheels", "Wheel Parts",
                    "Wheels & Hubs", "Tires", "Tires & Tubes", "Seating", "Seats & Posts", "Braking", "Brakes"),
     "order": ["Race", "Freestyle"]},
    {"key": "material", "label": "Material", "param": "bmx_material", "categories": ()},
    {"key": "color", "label": "Color", "param": "bmx_color", "categories": ()},
) + protection.facet_fields("bmx", ("Protection", "Helmets", "Goggles", "Gloves")) \
  + footwear.facet_fields("bmx") + packs.facet_fields("bmx") \
  + apparel.facet_fields("bmx", gender_categories=("Apparel", "Protection", "Helmets", "Gloves", footwear.HEADING))


# Each heading's filters, most asked-for first (Wave C M4, C-C4). Fields a
# heading doesn't list, Condition included, follow in their usual order.
_GEAR = ("prot_size", "apparel_gender", "protects", "certification", "rotational", "helmet_style", "age")
ORDER = {
    "Bikes": ("wheel_size", "discipline", "top_tube", "hub_type", "driver", "drive_side", "axle", "material", "color"),
    "Frames & Forks": ("kind", "discipline", "wheel_size", "top_tube", "fork_offset", "axle", "material", "color"),
    "Bars & Steering": ("kind", "bar_rise", "stem_type", "stem_reach", "discipline", "material", "color"),
    "Drivetrain": ("kind", "teeth", "crank_length", "drive_side", "discipline", "material", "color"),
    "Wheels & Hubs": ("kind", "wheel_size", "hub_type", "driver", "drive_side", "hub_holes", "axle", "discipline",
                      "material", "color"),
    "Tires & Tubes": ("kind", "wheel_size", "tire_width", "discipline", "color"),
    "Seats & Posts": ("kind", "seat_style", "discipline", "material", "color"),
    "Brakes": ("kind", "discipline", "material", "color"),
    "Helmets": _GEAR,
    "Protection": _GEAR,
    "Gloves": _GEAR,
    "Shoes": ("shoe_size", "apparel_gender", "color"),
}


def rank(key):
    """"Bikes:1 Wheels & Hubs:2": a field's position on each heading that
    orders it, for the sidebar's data-rank (sports/facets.py)."""
    return " ".join(f"{heading}:{keys.index(key) + 1}" for heading, keys in ORDER.items() if key in keys)
