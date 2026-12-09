"""Snowboard filters, modelled on Tactics' (owner, 2026-11-29: "use all the
filters Tactics does"). Values come from sports/snowboard/specs.py."""
from sports import apparel, packs, protection
from sports.snowboard import specs

BOARD = ("Snowboards",)
GEAR = ("Snowboards", "Bindings", "Boots")
WEARABLE = GEAR + ("Helmets", "Goggles", "Gloves", "Protection", "Backpacks", "Packs")

FIELDS = (
    {"key": "board_size", "label": "Size (cm)", "param": "snow_size", "categories": BOARD},
    {"key": "board_width", "label": "Width", "param": "snow_width", "categories": BOARD, "order": list(specs.WIDTHS)},
    {"key": "gender", "label": "Gender", "param": "snow_gender", "categories": WEARABLE, "order": list(specs.GENDERS)},
    {"key": "ride_style", "label": "Ride style", "param": "snow_ride", "categories": GEAR,
     "order": list(specs.RIDE_STYLES)},
    {"key": "ability", "label": "Ability level", "param": "snow_ability", "categories": BOARD,
     "order": list(specs.ABILITIES)},
    {"key": "profile", "label": "Profile", "param": "snow_profile", "categories": BOARD, "order": list(specs.PROFILES)},
    {"key": "shape", "label": "Shape", "param": "snow_shape", "categories": BOARD, "order": list(specs.SHAPES)},
    {"key": "flex", "label": "Flex", "param": "snow_flex", "categories": GEAR, "order": list(specs.FLEXES)},
    {"key": "binding_size", "label": "Binding size", "param": "snow_bsize", "categories": ("Bindings",),
     "order": list(specs.BINDING_SIZES)},
    {"key": "binding_type", "label": "Binding type", "param": "snow_btype", "categories": ("Bindings",),
     "order": list(specs.BINDING_TYPES)},
    {"key": "boot_size", "label": "Boot size (US)", "param": "snow_bootsize", "categories": ("Boots",)},
    {"key": "lacing", "label": "Lacing", "param": "snow_lacing", "categories": ("Boots",), "order": list(specs.LACING)},
    # Ski's goggle filters (Wave C audit C3, 2026-12-07), with Snowboard's
    # own URL parameters.
    {"key": "goggle_size", "label": "Frame size", "param": "snow_gsize", "categories": ("Goggles",),
     "order": ["Small", "Medium", "Large", "XL"]},
    {"key": "goggle_fit", "label": "Fit", "param": "snow_gfit", "categories": ("Goggles",)},
    {"key": "goggle_lens", "label": "Lens", "param": "snow_glens", "categories": ("Goggles",)},
    {"key": "lens_shape", "label": "Lens shape", "param": "snow_lshape", "categories": ("Goggles",),
     "order": ["Cylindrical", "Spherical", "Toric"]},
) + protection.facet_fields("snowboard", ("Helmets", "Protection", "Gloves")) + packs.facet_fields("snowboard") \
  + apparel.facet_fields("snowboard")
