"""Impact shorts, crash pants, padded shorts and hockey girdles land in
Hips & Tailbone on every sport where they're listed (owner, 2026-12-18)."""
import json
import tempfile
import unittest
from pathlib import Path

import protection as skate_protection
import sports
from sports import facets, protection, snow_armor

HIPS = "Hips & Tailbone"

# Titles as US stores list them: the brands the owner named.
IMPACT_SHORTS = (
    "Burton Total Impact Shorts", "Burton Women's Total Impact Shorts", "Burton Kids' Total Impact Shorts",
    "Burton Women's G-Form Impact Shorts", "POC Hip VPD 2.0 Shorts", "Pro-Tec Impact Shorts",
    "Rippl RTX Impact Shorts", "Demon X V7 D3O Shorts", "Demon Zero RF Shorts", "Demon Zero D3O Women's Shorts",
    "Padded Compression Shorts — Demon SKINN, Women's Base Layer", "Dainese Action Short Evo",
    "Dainese Hard Short E1", "EVOC Crash Pants", "Amplifi Salvo Pant", "Amplifi MKX Pant", "TSG Crash Pant A",
    "TSG Crash Pant All Terrain", "TSG Women's Crash Pant Carna Protective Shorts - Black",
    "G-Form Pro-X3 Bike Liner Shorts", "G-Form MX Impact Shorts", "Leatt Impact Shorts 3DF 3.0",
    "Leatt Impact Pants 3DF 6.0", "O'Neal Pro Impact Shorts", "CORE Protection Stealth Impact Shorts",
    "Cased Snowboard & Ski Inner Protective Shorts", "Bodyprox Padded Shorts",
    "Triple 8 Bumsaver - Barbie Patin Signature Edition", "Triple 8 Bike Bumsaver Padded Shorts",
    "Mission Compression Inline Hockey Girdle", "Bauer ACP Elite Girdle - Senior", "Bauer ACP Pro Girdle",
    "CCM JetSpeed Girdle", "CCM Inline Hockey Girdle", "Warrior Alpha Girdle",
)
KITS = (
    "Demon United Send It Starter Kit — Padded Shorts + Knee Pads",
    "Demon United Ground Zero Kit — Zero RF Padded Shorts + Knee Pads",
    "Demon United Park Rat Kit — Padded Shorts + Wrist Guards",
    "Demon United Full Send Loadout — Shorts, Knee & Wrist Guards",
)
NOT_HIPS = (
    # A 2-layer shell ski pant (Utah Ski), and chamois liners for the saddle.
    "Picture Mens Impact Pants 2025", "Fox Racing Tecbase Liner Short - Womens - Black",
    "Pearl Izumi Padded Liner Shorts", "Specialized Men's Traction Shorts - Black",
)


class Words(unittest.TestCase):
    def test_impact_shorts_protect_hips(self):
        for title in IMPACT_SHORTS:
            self.assertIn(HIPS, protection.protects(title), title)

    def test_kits_with_shorts_protect_hips_too(self):
        for title in KITS:
            kinds = protection.protects(title)
            self.assertIn(HIPS, kinds, title)
            self.assertGreater(len(kinds), 1, title)

    def test_shell_pants_and_chamois_liners_dont(self):
        self.assertEqual(protection.protects("Fox Racing Tecbase Liner Short - Womens - Black", "Body Armor Underwear"), [])
        for title in NOT_HIPS:
            self.assertNotIn(HIPS, protection.protects(title), title)

    def test_hockey_girdles_stay_on_our_sports(self):
        for sport in ("ski", "snowboard", "bmx", "mtb", "skate"):
            self.assertTrue(protection.suits(sport, "Mission Compression Inline Hockey Girdle"), sport)
        # Hockey shoulder pads too, since the crossover policy (owner, 2026-12-18).
        self.assertTrue(protection.suits("ski", "Bauer Supreme Hockey Shoulder Pads"))


class Skate(unittest.TestCase):
    def test_type_is_hip(self):
        for title in IMPACT_SHORTS:
            self.assertEqual(skate_protection.classify(title), "Hip & Tailbone", title)

    def test_kits_carry_hip_as_well(self):
        self.assertEqual(skate_protection.tokens("Knee Pads", KITS[0]), "knee,hip")
        self.assertEqual(skate_protection.tokens("Wrist Guards", KITS[2]), "wrist,hip")
        self.assertEqual(skate_protection.tokens("Pad Set", KITS[3]), "set,hip")
        # A stored "Other" from before the words knew the piece.
        self.assertEqual(skate_protection.tokens("Other", "TSG Women's Crash Pant Carna Protective Shorts"), "hip")
        self.assertEqual(skate_protection.tokens("Knee Pads", "Triple 8 Saver Series Knee Pads"), "knee")

    def test_skate_page_uses_these_tokens(self):
        import page
        self.assertIs(page.protection_tokens, skate_protection.tokens)


def _item(name, store, url, part="Protection", **extra):
    return dict({"name": name, "store": store, "part": part, "price_new": "53.00", "price_old": "75.00", "url": url}, **extra)


class Snow(unittest.TestCase):
    """Skate's listings have no spec offers; on Snowboard and Ski they get
    one, so the Protects filter finds them under Hips & Tailbone."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        skate = {"Demon_Protection": [_item(KITS[0], "Demon", "https://demon.test/send-it")],
                 "Exodus_Protection": [_item("TSG Women's Crash Pant Carna Protective Shorts - Black", "Exodus",
                                             "https://exodus.test/carna", protection_sizes=["S", "M"])]}
        for sport, data in ((sports.SKATE, skate), (sports.MTB, {}), (sports.BMX, {})):
            folder = self.root / sport.data_dir
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "previous_data.json").write_text(json.dumps(data))
            (folder / "price_history.json").write_text("{}")

    def _hips(self, sport_id, own):
        data, _ = snow_armor.merged(sport_id, own, {}, root=self.root)
        built = facets.payload(data, sports.SPORTS[sport_id])
        found = {url for url, entry in built["items"].items()
                 if any(HIPS in offer.get("specs", {}).get("protects", []) for offer in entry["offers"])}
        return data, found

    def test_kits_and_shorts_from_skate_shops(self):
        for sport_id in ("ski", "snowboard"):
            _, found = self._hips(sport_id, {})
            self.assertEqual(found, {"https://demon.test/send-it", "https://exodus.test/carna"}, sport_id)

    def test_protection_copy_replaces_apparel_copy(self):
        own = {"Exodus_Apparel": [_item("TSG Women's Crash Pant Carna Protective Shorts - Black", "Exodus",
                                        "https://exodus.test/carna", part="Apparel")]}
        data, found = self._hips("snowboard", own)
        self.assertIn("https://exodus.test/carna", found)
        parts = [entry["part"] for items in data.values() for entry in items if entry["url"] == "https://exodus.test/carna"]
        self.assertEqual(parts, ["Protection"])
        self.assertEqual(len(own["Exodus_Apparel"]), 1, "arguments unchanged")


if __name__ == "__main__":
    unittest.main()
