"""Mixed sale feeds must route the listing, not the retailer."""
import unittest

from bs4 import BeautifulSoup
import sports
from sports import rules
from sports.bmx.stores import MESEROLL
from stores import meseroll, shopify
from report import build_report_html


def product(title, kind, vendor):
    return dict(title=title, vendor=vendor, product_type=kind, handle="test",
                variants=[dict(option1="Black", option2="9.5", available=True,
                               price="50", compare_at_price="95")])


class MixedShop(unittest.TestCase):
    def test_skate_hardware_even_when_store_has_bmx_wheels(self):
        for duro in ("99", "101"):
            title = f"Spitfire Forumla Four {duro} Duro Skateboard Wheels"
            wheel = product(title, "Skate", "Spitfire")
            wheel["variants"][0].update(price="29.99", compare_at_price="44.95")
            bike = product("Odyssey BMX Front Wheel", "Wheels", "Odyssey")
            with sports.SKATE.active():
                rows = shopify.ShopifyScraper(meseroll.SHOP, "Wheels").products_from([bike, wheel])
                self.assertEqual([x["name"] for x in rows], [title])
            with sports.BMX.active():
                reader = shopify.ShopifyScraper(MESEROLL, "Wheels")
                self.assertEqual(reader.products_from([wheel, dict(wheel, product_type="Wheels")]), [])
                self.assertEqual(len(reader.products_from([bike])), 1)
            self.assertEqual(rules.mtb(title, "Wheels"), "skateboard hardware")

    def test_bmx_shoes_require_evidence_and_keep_available_size_prices(self):
        shoe = product("Vans Half Cab Wafflecup BMX Shoe", "Shoes", "Vans")
        variant = shoe["variants"][0]
        shoe["variants"] += [dict(variant, option2="10", price="65"),
                             dict(variant, option2="11", price="35", available=False),
                             dict(variant, option2="12", price="95")]
        with sports.BMX.active():
            reader = shopify.ShopifyScraper(MESEROLL, "Sneakers")
            self.assertEqual(reader.products_from([dict(shoe, title="Vans Skate Shoe")]), [])
            unknown = dict(variant)
            del unknown["available"]
            no_stock, = reader.products_from([dict(shoe, variants=[unknown], body_html="Sizes 8 to 12")])
            self.assertEqual(no_stock["shoe_sizes"], [])
            row, = reader.products_from([shoe])
        self.assertEqual(row["brand"], "Vans")
        self.assertEqual(row["shoe_sizes"], ["9.5", "10"])
        self.assertEqual(row["shoe_prices"], {"9.5": "50.00", "10": "65.00"})
        rows = [dict(row, url=f"https://example.org/shoes/{i}") for i in range(5)]
        html = build_report_html({"Meseroll_Sneakers": rows}, {}, {}, set(), sport=sports.BMX)
        soup = BeautifulSoup(html, "html.parser")
        self.assertIn("Shoes", soup.get_text())
        # BMX shows them under Shoes, with the sidebar's Shoe size filter
        # (sports/footwear.py, 1.1): one value per in-stock sale size.
        self.assertIn('data-tech-key="shoe_size"', html)
        self.assertIn('data-value="US 10"', html)
        self.assertNotIn('data-value="US 11"', html)
