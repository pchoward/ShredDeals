"""Peter Glenn (owner, 2026-12-05): BigCommerce sale pages for Ski, Snowboard and Apparel."""

import unittest
import urllib.robotparser

import sports
from sports import peterglenn


def card(entity, name, brand, categories, was, sale, gender="Men", url=None, commented_was=""):
    url = url or f"https://peterglenn.com/{entity}/"
    was_block = (f'<div class="price-section price-section--withoutTax rrp-price--withoutTax"> <span> Was </span>'
                 f' <span data-product-rrp-price-without-tax class="price price--rrp"> ${was} </span> </div>'
                 if was else
                 '<div class="price-section rrp-price--withoutTax" style="display: none;">'
                 ' <span data-product-rrp-price-without-tax class="price price--rrp"> </span> </div>')
    return f'''<li class="product"> <article class="card dsadsafffsf sale product--custom-card-{entity}"
      data-test="card-{entity}" data-entity-id="{entity}" data-name="{name}"
      data-product-category=" {categories} " data-product-brand="{brand}" data-product-price=" {sale} ">
      <!-- <p class="rrp_without_tax">{commented_was}</p>-->
      <figure class="card-figure" data-url="{url}"> <a href="{url}">
      <img src="https://cdn11.bigcommerce.com/s-gvjzgt2kex/images/stencil/500x659/products/{entity}/1/x.jpg?c=1" alt="" /></a></figure>
      <div class="card-body"> <h3 class="card-title bold"> <a href="{url}"> {name} </a> </h3>
      <div class="js-banners-meta" style="display:none;">
        <div class="js-banner-meta" data-banner-name="Product Gender" data-banner-value="{gender}"> </div>
        <div class="js-banner-meta" data-banner-name="On Sale" data-banner-value="YES"> </div> </div>
      <div class="card-text" data-test-info-type="price"> {was_block}
      <div class="price-section price-section--withoutTax non-sale-price--withoutTax" style="display: none;">
        <span data-product-non-sale-price-without-tax class="price price--non-sale"> </span> </div>
      <div class="price-section price-section--withoutTax"> <span class="price-now-label"> Sale: </span>
        <span data-product-price-without-tax class="price--withoutTax-simple price price--withoutTax"> ${sale}</span>
      </div> </div> </div> </article> </li>'''


SKI_PAGE = "".join([
    card(12616, "Whitespace Leather Riding Glove (Men&#x27;s)", "WhiteSpace",
         "Men&#x27;s, Ski, Snowboard, Men&#x27;s/Gloves, Ski/Gloves, Snowboard/Gloves, Ski/Gloves/Ski", "189.00", "129.99"),
    card(20001, "Rossignol Experience 82 Basalt Skis (Men&#x27;s) 2026", "Rossignol", "Ski, Ski/Skis, Men&#x27;s",
         "699.99", "489.99"),
    card(20002, "Tecnica Mach1 MV 110 Ski Boots (Men&#x27;s)", "Tecnica", "Ski, Ski/Ski Boots", "799.99", "559.99"),
    card(20003, "Sorel Caribou Boots (Women&#x27;s)", "Sorel", "Women&#x27;s, Ski, Ski/Apres Footwear",
         "189.99", "129.99", gender="Women"),
    card(20004, "Smith Squad Goggles", "Smith", "Ski, Ski/Goggles", "120.00", "89.99"),
    card(20005, "Giro Ledge MIPS Helmet", "Giro", "Ski, Ski/Helmets", "119.95", "79.99"),
    # No "Was" shown: the commented-out price isn't a markdown.
    card(20006, "Atomic Redster Poles", "Atomic", "Ski, Ski/Poles", "", "49.99", commented_was="69.99"),
]) + '<a href="/ski/?On+Sale=YES&amp;page=2">2</a> <a href="/ski/?On+Sale=YES&amp;page=3">3</a>'

SNOW_PAGE = "".join([
    card(30001, "Burton Moto BOA Snowboard Boots (Men&#x27;s)", "Burton", "Snowboard, Snowboard/Snowboard Boots",
         "299.95", "209.95"),
    card(30002, "Burton Custom Camber Snowboard 2026", "Burton", "Snowboard, Snowboard/Snowboards",
         "649.95", "454.95", gender="Unisex"),
    card(30003, "Union Force Snowboard Bindings (Women&#x27;s)", "Union", "Snowboard, Snowboard/Snowboard Bindings",
         "269.99", "199.99", gender="Women"),
    card(30004, "Volcom L Gore-Tex Jacket (Men&#x27;s)", "Volcom", "Snowboard, Snowboard/Jackets", "330.00", "231.00"),
])


def parse(sport_id, part, page):
    with sports.SPORTS[sport_id].active():
        return peterglenn.PeterGlennScraper(sport_id, part).parse(page)


class PeterGlennTests(unittest.TestCase):
    def test_tiles_read_the_card_data_and_ignore_commented_prices(self):
        found = {tile["id"]: tile for tile in peterglenn.tiles(SKI_PAGE)}
        glove = found["12616"]
        self.assertEqual((glove["name"], glove["brand"], glove["price"], glove["was"], glove["gender"]),
                         ("Whitespace Leather Riding Glove (Men's)", "WhiteSpace", 129.99, 189.0, "Men"))
        self.assertEqual(glove["url"], "https://www.peterglenn.com/12616/")
        self.assertIn("Ski/Gloves", glove["categories"])
        self.assertTrue(glove["image"].startswith("https://cdn11.bigcommerce.com/"))
        self.assertIsNone(found["20006"]["was"])
        self.assertEqual(peterglenn.last_page(SKI_PAGE), 3)

    def test_ski_parts_follow_the_store_s_categories(self):
        tiles = {tile["id"]: tile for tile in peterglenn.tiles(SKI_PAGE)}
        self.assertEqual({key: peterglenn.part_for("ski", tile) for key, tile in tiles.items()}, {
            "12616": "Protection", "20001": "Skis", "20002": "Boots", "20003": "Apparel",
            "20004": "Protection", "20005": "Helmets", "20006": "Poles"})

    def test_ski_listings(self):
        skis = parse("ski", "Skis", SKI_PAGE)
        self.assertEqual(len(skis), 1)
        ski = skis[0]
        self.assertEqual((ski["store"], ski["price_new"], ski["price_old"], ski["brand"]),
                         ("Peter Glenn", "489.99", "699.99", "Rossignol"))
        self.assertEqual(ski["technical_specs"]["gender"], ["Men"])
        self.assertEqual(parse("ski", "Boots", SKI_PAGE)[0]["name"], "Tecnica Mach1 MV 110 Ski Boots (Men's)")
        self.assertEqual(parse("ski", "Poles", SKI_PAGE), [])  # no "Was" price

    def test_snowboard_listings(self):
        boots = parse("snowboard", "Boots", SNOW_PAGE)
        self.assertEqual([b["name"] for b in boots], ["Burton Moto BOA Snowboard Boots (Men's)"])
        self.assertEqual(boots[0]["technical_specs"]["lacing"], ["BOA"])
        board = parse("snowboard", "Snowboards", SNOW_PAGE)[0]
        self.assertEqual(board["technical_specs"]["profile"], ["Camber"])
        self.assertEqual(board["technical_specs"]["gender"], ["Unisex"])
        binding = parse("snowboard", "Bindings", SNOW_PAGE)[0]
        self.assertEqual(binding["technical_specs"]["gender"], ["Women's"])

    def test_apparel_listings(self):
        jacket = parse("snowboard", "Apparel", SNOW_PAGE)[0]
        self.assertEqual(jacket["technical_specs"]["apparel_type"], ["Jackets"])
        self.assertEqual(jacket["technical_specs"]["apparel_gender"], ["Men's"])
        # Gloves are gear (the Gloves heading), not apparel.
        self.assertEqual([i["name"] for i in parse("ski", "Protection", SKI_PAGE)],
                         ["Whitespace Leather Riding Glove (Men's)", "Smith Squad Goggles"])
        from sports.headings import heading
        glove = parse("ski", "Protection", SKI_PAGE)[0]
        self.assertEqual(heading("ski", glove), "Gloves")

    def test_pages_follow_robots_and_stop_when_nothing_is_new(self):
        robots = urllib.robotparser.RobotFileParser()
        robots.parse(["User-agent: *", "Disallow: /cart.php"])
        asked, waits = [], []

        def fetch(url):
            asked.append(url)
            # Page 2 has the snowboard cards; page 3 repeats page 1 (nothing new).
            return {"1": SKI_PAGE, "2": SNOW_PAGE}.get(url.rsplit("=", 1)[1], SKI_PAGE)

        found = peterglenn.load("ski", "apparel", fetch=fetch, sleep=waits.append, policy=(robots, None))
        self.assertEqual(len(found), 11)
        self.assertEqual([url.rsplit("=", 1)[1] for url in asked], ["1", "2", "3"])
        self.assertEqual(waits, [peterglenn.PAGE_DELAY, peterglenn.PAGE_DELAY])
        blocked = urllib.robotparser.RobotFileParser()
        blocked.parse(["User-agent: *", "Disallow: /ski/"])
        self.assertIsNone(peterglenn.load("ski", "gear", fetch=fetch, sleep=waits.append, policy=(blocked, None)))

    def test_gear_comes_from_every_gear_section_and_a_missing_one_is_skipped(self):
        robots = urllib.robotparser.RobotFileParser()
        robots.parse(["User-agent: *", "Disallow: /cart.php"])
        asked = []

        def fetch(url):
            asked.append(url)
            if "/ski/poles/" in url:
                return None  # a section that isn't there
            return SKI_PAGE if url.endswith("page=1") and "/ski/skis/" in url else ""

        found = peterglenn.load("ski", "gear", fetch=fetch, sleep=lambda s: None, policy=(robots, None))
        self.assertEqual(len(found), 7)
        # The section decides: a ski named "... Ski (Men's) 2026" is a ski.
        self.assertEqual({peterglenn.part_for("ski", tile) for tile in found}, {"Skis"})
        sections = {url.split("?")[0] for url in asked}
        self.assertEqual(sections, {peterglenn.BASE + path for path in peterglenn.SECTIONS["ski"]["gear"]})

    def test_registered_for_ski_snowboard_and_apparel(self):
        from sports import apparel_stores
        from sports.ski import stores as ski
        from sports.snowboard import stores as snow
        for scrapers in (ski.scrapers(), snow.scrapers(), apparel_stores.scrapers_for("ski"),
                         apparel_stores.scrapers_for("snowboard")):
            self.assertIn("Peter Glenn", {s.name for s in scrapers})


if __name__ == "__main__":
    unittest.main()
