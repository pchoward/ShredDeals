"""CCS decks, wheels and trucks from the clearance feed (store monitor,
2027-01-01): the rendered clearance grids stopped parsing on 12-30 (838
cards, 0 products), so these parts read products.json like the rest."""
import unittest

from stores import ccs


def product(title, kind, handle, price="40.00", compare="60.00"):
    return {"title": title, "product_type": kind, "handle": handle, "body_html": "",
            "variants": [{"price": price, "compare_at_price": compare, "available": True, "title": "Default"}]}


FEED = [
    product("Baker Tyson Peterson Trollsafari Skateboard Deck - 8.25\"", "Skateboard Deck", "baker-deck"),
    product("Spitfire Classics Skateboard Wheels - 56mm", "Skateboard Wheels", "spitfire-wheels"),
    product("Independent Stage 11 Forged Titanium Skateboard Trucks - Polished - 129mm", "Skateboard Trucks", "indy"),
    product("Thrasher Trucker Hat", "Hats", "trucker"),
    product("Element Section Complete Skateboard - 8.00\"", "Skateboard Complete", "element-complete"),
    product("Mob Grip Tape Sheet", "Grip tape", "mob-grip"),
]


class FeedHardgoods(unittest.TestCase):
    def names(self, part):
        return [item["name"] for item in ccs.CCSCatalogScraper(part).products_from(FEED)]

    def test_each_part_gets_only_its_own_products(self):
        self.assertEqual(self.names("Decks"), ['Baker Tyson Peterson Trollsafari Skateboard Deck - 8.25"'])
        self.assertEqual(self.names("Wheels"), ["Spitfire Classics Skateboard Wheels - 56mm"])
        self.assertEqual(self.names("Trucks"),
                         ["Independent Stage 11 Forged Titanium Skateboard Trucks - Polished - 129mm"])

    def test_a_deck_keeps_its_width(self):
        [deck] = ccs.CCSCatalogScraper("Decks").products_from(FEED)
        self.assertEqual(deck["size"], "8.25")
        self.assertEqual((deck["price_new"], deck["price_old"]), ("40.00", "60.00"))

    def test_untyped_products_fall_back_to_the_title(self):
        self.assertTrue(ccs._catalog_match({"title": "Real Lintell Mascot Deck 8.5", "product_type": ""}, "Decks"))
        self.assertFalse(ccs._catalog_match({"title": "Independent Trucker Cap", "product_type": ""}, "Trucks"))
        self.assertFalse(ccs._catalog_match({"title": "Spitfire Wheel Wax", "product_type": ""}, "Wheels"))

    def test_the_run_reads_them_from_the_feed(self):
        parts = {scraper.part: type(scraper).__name__ for scraper in ccs.scrapers()}
        for part in ("Decks", "Wheels", "Trucks"):
            self.assertEqual(parts[part], "CCSCatalogScraper", part)


if __name__ == "__main__":
    unittest.main()
