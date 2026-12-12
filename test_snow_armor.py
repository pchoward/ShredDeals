"""Snow-suitable armor from the bike and skate shops on Snowboard and Ski
(owner, 2026-12-11)."""
import json
import tempfile
import unittest
from pathlib import Path

import sports
from sports import snow_armor


def item(name, store="Cambria", part="Protection", url=None):
    return {"name": name, "store": store, "part": part, "price_new": "40.00", "price_old": "80.00",
            "url": url or "https://shop.test/" + name.lower().replace(" ", "-")}


class WhatCounts(unittest.TestCase):
    def test_body_armor_and_soft_knees(self):
        for name in ("TSG Women's Crash Pant Carna Protective Shorts", "Triple 8 Bumsaver",
                     "Demon Flexmeter Wrist Guards", "EVOC Protector Vest Women", "Triple 8 BashGuard Padded Top",
                     "G-Form Pro Padded Compression Knee Sleeves", "Triple 8 Reversible Soft Knee Pads",
                     "7iDP Control Shoulder Support - Left"):
            self.assertTrue(snow_armor.snow_armor(item(name)), name)

    def test_left_out(self):
        for name in ("Pro-Tec Street Knee Pads", "Fox Launch Knee/Shin Pads", "Race Face Indy Elbow",
                     "Giro Montaro MIPS Helmet", "Fox Baseframe Pro Sleeveless Chest Guard",
                     "Impala Rollerskates Protective Set - Knee Pads, Elbow, Wrist Guards",
                     "Fox Racing Tecbase Liner Short", "Smith Squad Goggles"):
            self.assertFalse(snow_armor.snow_armor(item(name)), name)


class Merge(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        for sport, data in ((sports.MTB, {"Cambria_Protection": [item("Demon X V7 Padded Shorts", url="u1"),
                                                                 item("Race Face Indy Elbow", url="u2")]}),
                            (sports.SKATE, {"CCS_Protection": [item("Triple 8 Bumsaver", "CCS", url="u3")],
                                            "CCS_Decks": [item("Baker Deck Wrist", "CCS", part="Decks", url="u4")]}),
                            (sports.BMX, {})):
            folder = self.root / sport.data_dir
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "previous_data.json").write_text(json.dumps(data))
            (folder / "price_history.json").write_text(json.dumps({"u1": {"store": "Cambria"}}))

    def test_adds_snow_armor_under_protection(self):
        own = {"Tactics_Protection": [item("Burton G-Form Impact Shorts", "Tactics", url="u0")]}
        data, history = snow_armor.merged("snowboard", own, {}, root=self.root)
        urls = sorted(i["url"] for items in data.values() for i in items)
        self.assertEqual(urls, ["u0", "u1", "u3"])
        self.assertEqual(data["Cambria_Protection"][0]["part"], "Protection")
        self.assertIn("u1", history)
        self.assertEqual(len(own["Tactics_Protection"]), 1, "arguments unchanged")

    def test_only_snow_pages(self):
        data, _ = snow_armor.merged("mtb", {}, {}, root=self.root)
        self.assertEqual(data, {})

    def test_no_duplicates(self):
        own = {"CCS_Protection": [item("Triple 8 Bumsaver", "CCS", url="u3")]}
        data, _ = snow_armor.merged("ski", own, {}, root=self.root)
        self.assertEqual([i["url"] for i in data["CCS_Protection"]], ["u3"])


if __name__ == "__main__":
    unittest.main()
