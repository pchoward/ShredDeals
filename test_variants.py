"""One listing per product when a store lists each size and colour as its own
product (owner review, 2026-12-06: 19+ cards of Bike Mart's Short Trek Quantum)."""

import unittest

import sports
from sports import apparel_merge, variants


def item(name, price="10.93", old="109.99", part="Apparel", **extra):
    return dict({"name": name, "url": "https://shop.example/" + name.replace(" ", "-").lower(), "price_new": price,
                 "price_old": old, "part": part, "store": "Bike Mart"}, **extra)


class VariantTests(unittest.TestCase):
    def test_sizes_and_colours_fold_into_one_listing_with_every_size(self):
        listings = [item(f"Short Trek Quantum Women {size} {colour}")
                    for size in ("Small", "Medium", "X-Large", "1X") for colour in ("Black", "Chinchilla")]
        [kept] = variants.collapse(listings)
        self.assertEqual(kept["variants"], 8)
        self.assertEqual(kept["url"], listings[0]["url"])
        sizes = {s for offer in kept["technical_offers"] for s in offer["specs"].get("apparel_size", [])}
        self.assertEqual(sizes, {"S", "M", "XL"})  # "1X" is a plus size, not XL

    def test_colours_after_a_dash_fold_but_genders_and_prices_stay_apart(self):
        listings = [item("Royal Quantum Short Sleeve MTB Jersey - Black", "17.99", "49.99"),
                    item("Royal Quantum Short Sleeve MTB Jersey - Flo Yellow", "17.99", "49.99"),
                    item("Royal Quantum Short Sleeve MTB Jersey - Womens - Black", "17.99", "49.99"),
                    item("Royal Quantum Short Sleeve MTB Jersey - Gray", "19.99", "49.99")]
        kept = variants.collapse(listings)
        self.assertEqual([k["name"] for k in kept], ["Royal Quantum Short Sleeve MTB Jersey - Black",
                                                     "Royal Quantum Short Sleeve MTB Jersey - Womens - Black",
                                                     "Royal Quantum Short Sleeve MTB Jersey - Gray"])
        self.assertEqual(kept[0]["variants"], 2)
        self.assertNotIn("variants", kept[1])

    def test_parts_and_tires_are_untouched(self):
        tires = [item("Maxxis Minion DHF Tire - 27.5 x 2.5, Tubeless", "95", "120", part="Tires"),
                 item("Maxxis Minion DHF Tire - 29 x 2.5, Tubeless", "95", "120", part="Tires")]
        self.assertEqual(variants.collapse(tires), tires)

    def test_the_page_build_folds_off_skate_only(self):
        data = {"Bike Mart_Apparel": [item("Short Trek Quantum Women Small Black"),
                                      item("Short Trek Quantum Women Medium Black")]}
        folded, _, _, _ = apparel_merge.merged(sports.MTB, data, {}, {}, [], root="/nonexistent")
        self.assertEqual(len(folded["Bike Mart_Apparel"]), 1)
        self.assertEqual(len(data["Bike Mart_Apparel"]), 2)  # the input is unchanged
        same, _, _, _ = apparel_merge.merged(sports.SKATE, data, {}, {}, [], root="/nonexistent")
        self.assertEqual(len(same["Bike Mart_Apparel"]), 2)


if __name__ == "__main__":
    unittest.main()
