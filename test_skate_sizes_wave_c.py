"""Shoe and truck sizes from store options (Wave C audit H7, C-C3 Skate)."""
import unittest

import truck_fit
from part_specs import shoe_size_token
from stores.ccs import _shoe_offers
from stores.skatewarehouse import add_truck_sizes, truck_offers_from_html

ROW = ('<tr data-code="{code}" class="subproduct cf"><td><span class="name"><strong>{name}</strong></span>'
       '<span class="available ">{stock}</span>$<span class="price">{price}</span><ul class="stylelist fl">'
       '<li><span class="style" data-styleabbrev="Color">Color</span>: <span class="styleitem">Silver</span></li>'
       '<li><span class="style" data-styleabbrev="SIZE">Truck Sizes</span>: <span class="styleitem">{size}</span></li>'
       '</ul></td></tr>')


class ShoeSizeOptions(unittest.TestCase):
    def test_store_formats(self):
        self.assertEqual(shoe_size_token("8.0 M", exact=True), "8")      # Kinetic
        self.assertEqual(shoe_size_token("M 9 / W 10.5", exact=True), "9")  # Exodus
        self.assertEqual(shoe_size_token("9 US", exact=True), "9")
        self.assertEqual(shoe_size_token("10.5", exact=True), "10.5")

    def test_not_mens_sizes(self):
        self.assertEqual(shoe_size_token("M 3.5 / W 5", exact=True), "")  # under men's 4
        self.assertEqual(shoe_size_token("W 8 / M 6.5", exact=True), "")  # women's first
        self.assertEqual(shoe_size_token("8.25", exact=True), "")

    def test_shopify_offers(self):
        variants = [{"option1": "M 9 / W 10.5", "available": True, "price": "55.00", "compare_at_price": "75.00"},
                    {"option1": "M 10 / W 11.5", "available": False, "price": "55.00", "compare_at_price": "75.00"},
                    {"option1": "9.5 M", "available": True, "price": "50.00", "compare_at_price": "75.00"}]
        self.assertEqual(sorted(_shoe_offers(variants)), ["9", "9.5"])


class SkateWarehouseTruckSizes(unittest.TestCase):
    def page(self, *rows):
        return "<table>" + "".join(ROW.format(**row) for row in rows) + "</table>"

    def test_rows(self):
        html = self.page(dict(code="A", name='Independent Mid 129mm Truck 7.75" Tiago', stock="4+", price="14.45", size='7.75"'),
                         dict(code="B", name='Independent Mid 139mm Truck 8.0" Tiago', stock="No", price="15.95", size='8.0"'),
                         dict(code="C", name='Krux K5 Truck', stock="Yes", price="20.00", size='8.25"'))
        offers = truck_offers_from_html(html)
        self.assertEqual([(o["truck_size"], o["available"], o["price"]) for o in offers],
                         [("129mm", True, 14.45), ("139mm", False, 15.95), ('8.25"', True, 20.0)])

    def test_fits_and_listing(self):
        html = self.page(dict(code="A", name='Independent Mid 129mm Truck 7.75"', stock="4+", price="14.45", size='7.75"'))
        item = {"name": "Independent Mid Truck Tiago Lemos", "url": "u", "price_old": "28.95"}
        add_truck_sizes([item], fetch=lambda url: html, sleep=lambda s: None)
        self.assertEqual(item["truck_sizes"], ["129mm"])
        self.assertEqual(item["spec_offers"][0]["compare_at_price"], 28.95)
        self.assertEqual(truck_fit.offers_for(dict(item, brand="Independent"))[0]["key"], "independent:129")

    def test_unreadable_page_changes_nothing(self):
        item = {"name": "x", "url": "u"}
        add_truck_sizes([item], fetch=lambda url: "", sleep=lambda s: None)
        self.assertNotIn("spec_offers", item)


if __name__ == "__main__":
    unittest.main()
