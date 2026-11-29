"""Universal Cycles' Specials (owner, 2026-11-29): a PHP storefront, MSRP as
the regular price, robots.txt respected."""

import unittest
from urllib import robotparser

import sports
from sports.mtb import universal_cycles as uc


def tile(pid, name, price, msrp=None):
    deal = (f'<div class="text-success"><small><i>MSRP: ${msrp}<br>You save 50%!</i></small></div>' if msrp else "")
    return (f'<div class="col-xs-12 col-sm-4 col-md-3 col-lg-3 text-center product-box" style="margin: 0px;">'
            f'<div class="row"> <div class="col-xs-5 col-sm-12"> <a href="/shopping/product_details.php?id={pid}" '
            f'title="{name}"> <img src="/images/products/small/{pid}.jpg" alt="{name}" class="img-responsive"></div>'
            f' <div class="col-xs-7 col-sm-12"> <b> {name}</a><br> <div class="text-danger">On Special</div>'
            f'From: ${price}<br>{deal}</b></div></div></div>')


PAGE1 = ('<div class="shippingbanner">Ground Shipping: $9.99 - FREE on orders over $150!</div>'
         + tile(1, "RockShox Lyrik Select 29 Fork", "599.99", "1,049.00")
         + tile(2, "Shimano SLX M7100 Rear Derailleur", "89.99", "94.99")  # 5.3% off
         + tile(3, "Brooks Pitfield Backpack", "59.99", "200.00")
         + tile(4, "Maxxis Minion DHF 29 Tire", "64.99")  # no MSRP: not a confirmed markdown
         + tile(5, "Shimano Tiagra Road Brake Levers", "49.99", "89.99")
         + '<a href="/specials.php?resultpage=2&">2</a>')
PAGE2 = tile(6, "Race Face Chester Flat Pedals", "39.99", "64.99") + tile(1, "RockShox Lyrik Select 29 Fork", "599.99", "1,049.00")


def policy(disallow=""):
    parser = robotparser.RobotFileParser()
    parser.parse(["User-agent: *", f"Disallow: {disallow}"])
    return parser, 0


class TileTests(unittest.TestCase):
    def test_tiles_read_name_price_msrp_and_photo(self):
        found = uc.tiles(PAGE1)
        self.assertEqual(len(found), 5)
        fork = found[0]
        self.assertEqual((fork["id"], fork["name"], fork["price"], fork["msrp"]),
                         ("1", "RockShox Lyrik Select 29 Fork", 599.99, 1049.0))
        self.assertEqual(fork["image"], "https://www.universalcycles.com/images/products/small/1.jpg")
        self.assertIsNone(found[3]["msrp"])
        self.assertEqual(uc.last_page(PAGE1), 2)


class LoadTests(unittest.TestCase):
    def test_reads_every_page_once_spaced(self):
        urls, waits = [], []
        pages = {uc.PAGE.format(page=1): PAGE1, uc.PAGE.format(page=2): PAGE2}
        found = uc.load(fetch=lambda url: urls.append(url) or pages.get(url), sleep=waits.append, policy=policy())
        self.assertEqual([t["id"] for t in found], ["1", "2", "3", "4", "5", "6"])
        self.assertEqual(len(urls), 2)
        self.assertEqual(waits, [uc.PAGE_DELAY])

    def test_robots_and_failures(self):
        self.assertIsNone(uc.load(fetch=lambda url: self.fail(url), policy=policy("/specials.php")))
        self.assertIsNone(uc.load(fetch=lambda url: None, policy=policy()))


class ItemTests(unittest.TestCase):
    def items(self, part):
        with sports.MTB.session():
            return uc.UniversalCyclesScraper(part).items_from(uc.tiles(PAGE1 + PAGE2))

    def test_mtb_parts_with_msrp_as_the_was_price(self):
        forks = self.items("Forks & Shocks")
        self.assertEqual((forks[0]["name"], forks[0]["price_new"], forks[0]["price_old"]),
                         ("RockShox Lyrik Select 29 Fork", "599.99", "1049.00"))
        self.assertEqual(forks[0]["store"], "Universal Cycles")
        self.assertEqual(forks[0]["url"], "https://www.universalcycles.com/shopping/product_details.php?id=1")
        self.assertEqual([i["name"] for i in self.items("Pedals")], ["Race Face Chester Flat Pedals"])

    def test_left_out(self):
        drivetrain = [i["name"] for i in self.items("Drivetrain")]
        self.assertIn("Shimano SLX M7100 Rear Derailleur", drivetrain)  # 5.3% off is enough
        self.assertEqual([i["name"] for i in self.items("Tires")], [])  # no MSRP
        self.assertEqual([i["name"] for i in self.items("Brakes")], [])  # road levers

    def test_registered_for_mtb(self):
        names = {getattr(s, "name", "") for s in sports.SPORTS["mtb"].build_scrapers()}
        self.assertIn("Universal Cycles", names)


if __name__ == "__main__":
    unittest.main()
