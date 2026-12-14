"""C-X1: check the generated sidebar and both catalogs, without a browser.

python -m unittest test_filter_invariants                     # fresh fixture builds
FILTER_SITE=. python -m unittest test_filter_invariants       # checked-in pages
FILTER_SITE=/tmp/preview python -m unittest test_filter_invariants
"""
import html
import json
import os
import re
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

import search_index
import sports
from report import build_report_html
from sports.headings import headings


# Expected display sequences, independent of the renderer's order tables.
# Feed them to the real report builder backwards so input order cannot pass.
CASES = {
    "skate": {"Apparel": {"apparel_size": ["XS", "S", "M", "L", "XL", "28", "32", "One size"]}},
    "ski": {
        "Skis": {
            "waist": ["Under 85 mm", "85–94 mm", "105–114 mm", "115 mm and wider"],
            "length": ["Under 100 cm", "100–109 cm", "170–179 cm"],
            "radius": ["Short (under 16 m)", "Medium (16–20 m)", "Long (over 20 m)"],
            "ability": ["Beginner", "Intermediate", "Advanced", "Expert"],
            "gender": ["Men", "Women"],
        },
        "Boots": {
            "flex": ["Soft (under 80)", "Medium (80–100)", "Stiff (105–120)", "Very stiff (over 120)"],
            "last": ["Narrow (98 mm and under)", "Medium (99–101 mm)", "Wide (102 mm and over)"],
        },
        "Bindings": {"din": ["Up to 10", "11–13", "14 and up"], "brake": ["90 mm", "100 mm"]},
    },
    "snowboard": {
        "Boots": {
            "boot_size": ["3.5", "9", "10", "10.5"],
            "flex": ["Soft", "Medium-Soft", "Medium", "Medium-Stiff", "Stiff"],
        },
    },
    "mtb": {"Frames": {"frame_size": ["XS", "S", "M", "L", "XL", "S1", "S2"]}},
    "bmx": {"Wheels": {"driver": ["9T", "10T"]}},
}


def fixture(sport):
    data = {}
    for part, fields in CASES[sport.id].items():
        specs = {key: values[::-1] for key, values in fields.items()}
        if "gender" in specs:
            specs["gender"].append("Women's")
        data["Fixture_" + part] = [{
            "store": "Fixture", "part": part,
            "name": "Thrasher Flame Hoodie" if part == "Apparel" else "Fixture " + part,
            "url": f"https://example.test/{sport.id}/{part}", "brand": "Fixture",
            "price_new": "100", "price_old": "200",
            "technical_offers": [{"available": True, "price": 100, "compare": 200, "specs": specs}],
        }]
    return build_report_html(data, {}, sport=sport, generated_at="2026-12-14T00:00:00Z")


def normalized(label):
    text = " ".join(label.casefold().split()).replace("’", "'")
    return re.sub(r"^(women|men|kid)'?s$", r"\1", text.rstrip("'"))


def size_rank(label):
    if label == "One size":
        return (3, 0)
    sizes = ("XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL")
    if label in sizes:
        return (0, sizes.index(label))
    number = re.search(r"\d+(?:\.\d+)?", label)
    if not number:
        raise ValueError(f"Unrecognized size or range: {label!r}")
    return (1, float(number.group()), 0 if label.startswith(("Under ", "Up to ")) else 1)


DIMENSION = re.compile(r"\d+(?:[./]\d+)?\s*in", re.I)


def catalog_errors(catalog, technical):
    items = technical["items"]
    shared = 0
    # Do not key catalog rows by URL: duplicate listings can disagree on part.
    for row in catalog["items"].values():
        url = row["url"]
        if url in items:
            shared += 1
            if row["part"] != items[url]["part"]:
                yield f"{url}: catalog part {row['part']!r}, technical part {items[url]['part']!r}"
        if html.unescape(row["name"]) != row["name"]:
            yield f"{url}: encoded title {row['name']!r}"
        if DIMENSION.fullmatch(row.get("brand", "").strip()):
            yield f"{url}: dimension as brand {row['brand']!r}"
    if not shared:
        yield "No URLs shared between catalogs"


def sidebar_errors(sport, source, technical, *, is_fixture):
    # Avoid parsing megabytes of unrelated product JSON as DOM.
    drawer = re.search(r'<aside [^>]*id="filterDrawer".*?</aside>', source, re.S)
    if not drawer:
        yield "Missing filter drawer"
        return
    soup = BeautifulSoup(drawer[0], "html.parser")
    for brand in soup.select("button[data-brand]"):
        if DIMENSION.fullmatch(brand["data-brand"].strip()):
            yield f"Dimension in brand filter: {brand['data-brand']}"

    expected = {key: values for fields in CASES.get(sport.id, {}).values() for key, values in fields.items()}
    fields = {field["key"]: field for field in technical["fields"]}
    rendered = [s["data-section"][5:] for s in soup.select('section[data-section^="tech-"]')]
    if sorted(rendered) != sorted(fields):
        yield f"Technical sections {rendered} differ from catalog {sorted(fields)}"
    if is_fixture:
        for key in expected.keys() - fields.keys():
            yield f"{key}: fixture facet missing"
    for key, field in fields.items():
        section = soup.find("section", attrs={"data-section": "tech-" + key})
        if section is None:
            yield f"{key}: missing sidebar section"
            continue
        # BMX Type is intentionally available on All products.
        if (sport.id, key) != ("bmx", "kind"):
            owners = field.get("categories") or headings(sport)
            if section.get("data-for", "") != " ".join(owners):
                yield f"{key}: expected data-for {owners}, got {section.get('data-for')!r}"
        chips = [b for b in section.select("button[data-value]") if b["data-value"] not in ("", "all")]
        values = [b.select_one(".spec-label").get_text(strip=True) for b in chips]
        if not values or values != field["values"] or values != [b["data-value"] for b in chips]:
            yield f"{key}: chips disagree with technical values {values!r}"
        if len(set(map(normalized, values))) != len(values):
            yield f"{key}: duplicate normalized chips {values!r}"
        if is_fixture and key in expected and values != expected[key]:
            yield f"{key}: expected {expected[key]!r}, got {values!r}"
        if key in ("ability", "flex", "radius", "last") and key in expected:
            sequence = expected[key]
            if values != [v for v in sequence if v in values]:
                yield f"{key}: unexpected progression {values!r}"
        elif key in ("length", "waist", "din", "brake", "driver", "boot_size", "frame_size", "apparel_size"):
            if values != sorted(values, key=size_rank):
                yield f"{key}: out of order {values!r}"


class FilterInvariants(unittest.TestCase):
    def test_built_pages(self):
        root = os.environ.get("FILTER_SITE")
        for sport in sports.SPORTS.values():
            with self.subTest(sport=sport.id):
                path = Path(root) / sport.page_path if root else None
                source = path.read_text(encoding="utf-8") if path else fixture(sport)
                catalog = search_index._catalog_of(source, path)
                self.assertTrue(catalog and catalog["items"], "Missing or empty catalogJson")
                if path:
                    raw = search_index._tech_text(path, source)
                else:
                    match = search_index._TECH_JSON.search(source)
                    self.assertIsNotNone(match, "Missing technicalCatalog")
                    raw = match[1]
                self.assertTrue(raw, "Empty technicalCatalog")
                technical = json.loads(raw)
                self.assertTrue(technical["fields"], "No technical fields")
                problems = list(catalog_errors(catalog, technical))
                problems.extend(sidebar_errors(sport, source, technical, is_fixture=not root))
                if problems:
                    self.fail("\n".join(problems))

    def test_detects_misplaced_numeric_apparel_size(self):
        source = fixture(sports.SKATE)
        technical = json.loads(search_index._TECH_JSON.search(source)[1])
        damaged = source.replace(">One size</span>", ">26</span>")
        errors = list(sidebar_errors(sports.SKATE, damaged, technical, is_fixture=False))
        self.assertTrue(any("apparel_size: out of order" in error for error in errors), errors)

    def test_detects_conflicting_duplicate_url_and_bad_display_text(self):
        url = "https://example.test/frameset"
        item = {"url": url, "part": "Frames", "name": "Frameset"}
        technical = {"items": {url: {"part": "Frames"}}}
        for brand in ("9in", "1/8in", "1/4in", "10in"):
            with self.subTest(brand=brand):
                bad = dict(item, part="Bikes", name="Bike &reg;", brand=brand)
                errors = list(catalog_errors({"items": {"0": bad, "1": item}}, technical))
                self.assertEqual(len(errors), 3, errors)
                self.assertTrue(all(url in message for message in errors))

    def test_detects_sidebar_regressions(self):
        source = fixture(sports.SKI)
        technical = json.loads(search_index._TECH_JSON.search(source)[1])
        for old, new, reason in (
            ('data-for="Skis"', '', 'expected data-for'),
            ('>Men</span>', ">Women’s</span>", 'duplicate normalized chips'),
            ('>90 mm</span>', '>110 mm</span>', 'out of order'),
        ):
            with self.subTest(reason=reason):
                damaged = source.replace(old, new)
                errors = list(sidebar_errors(sports.SKI, damaged, technical, is_fixture=False))
                self.assertTrue(any(reason in error for error in errors), errors)
