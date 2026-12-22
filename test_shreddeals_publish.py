"""Production shell uses the live public Skate page, with no copied/stale catalog."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
from previews.publish import publish as _publish
from previews.shreddeals import HERE, SOURCE
from report import build_report_html
import sports


def site():
    """The deploy's build (ci/build_site.py): the pages are no longer committed (track 8 step 2)."""
    from built_site import site as built
    return built()


def publish(output, catalogs=None, **options):
    """Publish the homepage as the deploy does, with the sport pages it built."""
    return _publish(output, catalogs, pages=site(), **options)


def live_catalogs():
    return sports.published_catalogs(SOURCE, pages=site())


class ProductionNavigationTests(unittest.TestCase):
    def test_publish_writes_only_public_assets_with_live_skate_reference(self):
        with tempfile.TemporaryDirectory() as directory,patch('urllib.request.urlopen',side_effect=AssertionError('no network')):
            root=Path(directory)
            path=publish(root)
            self.assertEqual({str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()},
                             {'index.html','navigation/navigation.js','navigation/navigation.css','navigation/skate-bridge.js','navigation/search.js',
                              'navigation/page.css','navigation/mobile.css','navigation/page.js','navigation/sport-filters.js',
                              'discover/view.js','discover/mtb-dirt-jump/index.html','.well-known/ucp-agent.json',
                              'navigation/top-deals.json',
                      *{'navigation/'+sport+'-categories.json' for sport in ('skate', *live_catalogs())},
                      *{'navigation/search-'+sport+'.json' for sport in ('skate', *live_catalogs())},
                      *{'navigation/cards-'+sport+'.json' for sport in ('skate', *live_catalogs())}})
            html=path.read_text();soup=BeautifulSoup(html,'html.parser')
            config=json.loads(soup.select_one('#sportConfig').string)
            self.assertTrue(config['production'])
            self.assertEqual([s['id'] for s in config['sports']],['skate','ski','snowboard','mtb','bmx','top'])
            self.assertEqual(config['sports'][0]['catalog'],'sale_items_chart.html')
            self.assertNotIn('Development prototype',html)
            self.assertNotIn('live delivery is disabled',html)
            self.assertTrue(soup.select_one('noscript a[href="sale_items_chart.html"]'))
            # Other sports get a tab once their catalog has listings (sports.published_catalogs).
            live=live_catalogs()
            for sport in config['sports'][1:]:self.assertEqual(sport['catalog'],live.get(sport['id']))
            for name in ('navigation.js','navigation.css','skate-bridge.js'):
                self.assertEqual((root/'navigation'/name).read_bytes(),(HERE/name).read_bytes())

    def test_publisher_links_match_canonical_sitemap_and_keep_drafts_private(self):
        from urllib.parse import urlsplit
        from xml.etree import ElementTree

        footer_pages = {
            "/about/", "/how-it-works/", "/guides/",
            "/contact/", "/privacy/", "/terms/", "/affiliate-disclosure/",
        }
        guide_pages = {
            "/guides/skateboard-truck-sizing/",
            "/guides/spotting-real-gear-sales/",
            "/guides/ski-and-snowboard-sizing/",
            "/guides/bmx-and-mtb-sizing/",
        }
        pages = {"/"} | footer_pages | guide_pages
        urls = ElementTree.parse(SOURCE / "sitemap.xml").findall(".//{*}loc")
        self.assertEqual({node.text for node in urls},
                         {"https://shreddeals.com" + path for path in pages})
        titles = set()
        for path in pages:
            raw = ((site() if path == "/" else SOURCE) / path.strip("/") / "index.html").read_text(encoding="utf-8")
            soup = BeautifulSoup(raw, "html.parser")
            self.assertEqual(soup.select_one('link[rel="canonical"]')["href"],
                             "https://shreddeals.com" + path)
            self.assertTrue(soup.select_one('meta[name="description"]')["content"])
            self.assertEqual(soup.select_one('meta[property="og:url"]')["content"],
                             "https://shreddeals.com" + path)
            self.assertTrue(soup.select_one('meta[property="og:title"]')["content"])
            self.assertTrue(soup.select_one('meta[property="og:description"]')["content"])
            icons = {node["href"] for node in soup.select('link[rel="icon"]')}
            self.assertEqual(icons, {"/favicon.svg", "/favicon-48.png", "/favicon.ico"}, path)
            titles.add(soup.title.string)
            selector = ".publisher-links a" if path == "/" else "footer nav a"
            self.assertTrue(footer_pages <= {a["href"] for a in soup.select(selector)}, path)
            if path == "/":
                desc = soup.select_one('meta[name="description"]')["content"]
                self.assertIn("ShredDeals", desc)
                self.assertGreaterEqual(len(desc), 110)
                self.assertIsNotNone(soup.select_one("header.shell-header[data-nosnippet]"))
                self.assertIsNotNone(soup.select_one("#closedPanels[data-nosnippet]"))
                ld = [json.loads(node.string) for node in soup.select('script[type="application/ld+json"]')]
                self.assertEqual(ld, [{"@context": "https://schema.org", "@type": "WebSite",
                                       "name": "ShredDeals", "url": "https://shreddeals.com/"}])
                # Only the final Pages deployment installs analytics.
                self.assertNotIn("data-cf-beacon", raw)
                self.assertIn("https://static.cloudflareinsights.com", soup.select_one('meta[http-equiv="Content-Security-Policy"]')["content"])
                # AvantLink's verification tag was temporary (#534, #546); keep it gone.
                self.assertNotIn("avantlink", raw.lower())
            else:
                self.assertEqual(len(soup.select("main h1")), 1, path)
                scripts = [node.get("src") for node in soup.select("script")]
                self.assertEqual(scripts, [], path)
                self.assertNotIn("deals@", raw.lower(), path)
                for link in soup.select("a[href]"):
                    href = link["href"]
                    if href.startswith("mailto:"):
                        self.assertEqual(href, "mailto:alerts@shreddeals.com")
                    else:
                        self.assertIn(urlsplit(href).path, pages, f"{path} -> {href}")
        self.assertEqual(len(titles), len(pages))
        for slug in ("contact", "privacy", "terms"):
            self.assertIn("alerts@shreddeals.com", (SOURCE / slug / "index.html").read_text(encoding="utf-8"))
        robots = (SOURCE / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://shreddeals.com/sitemap.xml", robots)
        missing = BeautifulSoup((SOURCE / "404.html").read_text(encoding="utf-8"), "html.parser")
        self.assertIn("noindex", missing.select_one('meta[name="robots"]')["content"])
        self.assertTrue(footer_pages <= {a["href"] for a in missing.select("footer nav a")})
        self.assertIn('  - "docs"', (SOURCE / "_config.yml").read_text(encoding="utf-8"))

    def test_shared_link_metadata_and_static_navigation(self):
        from urllib.parse import urljoin

        def check_page(html, title, page_path, selector, current):
            soup = BeautifulSoup(html, 'html.parser')
            url = 'https://shreddeals.com/' + page_path
            self.assertEqual(soup.title.string, title)
            headings = soup.find_all('h1')
            self.assertEqual(len(headings), 1)
            if page_path:
                self.assertEqual(headings[0].text, f'ShredDeals: {current} deals')
                self.assertIn('sr-only', headings[0]['class'])
            else:
                self.assertEqual(headings[0], soup.select_one('main .site-tagline'))
            description = soup.select_one('meta[name="description"]')['content']
            self.assertTrue(description)
            for key, value in {
                'title': title, 'description': description, 'type': 'website', 'url': url,
            }.items():
                self.assertEqual(soup.select_one(f'meta[property="og:{key}"]')['content'], value)
            self.assertIsNone(soup.select_one('meta[property="og:image"]'))
            links = soup.select(selector)
            labels = ['Skate', 'Ski', 'Snowboard', 'MTB', 'BMX']
            if selector == '#sportTabs a':
                labels.append('Top deals')
                self.assertEqual(links[-1]['href'], '?sport=top')
                links = links[:-1]
            self.assertEqual([link.text for link in soup.select(selector)], labels)
            # On the homepage, a sport with no catalog yet (Snowboard before its
            # first scrape) links to ?sport=; catalog pages link to its page.
            live = live_catalogs()
            homepage = selector == '#sportTabs a'
            self.assertEqual([urljoin(url, link['href']) for link in links],
                             ['https://shreddeals.com/' + (sport.page_path if sport.is_default or sport.id in live
                                                           or not homepage else f'?sport={sport.id}')
                              for sport in sports.SPORTS.values()])
            self.assertEqual([link.text for link in links if link.get('aria-current') == 'page'], [current])
            self.assertNotIn('Coming soon', html)
            return soup

        with tempfile.TemporaryDirectory() as directory:
            soup = check_page(publish(Path(directory)).read_text(), 'ShredDeals · Gear on sale', '',
                              '#sportTabs a', 'Skate')
            self.assertEqual(len(soup.select('noscript a')), len(sports.SPORTS) + 1)
            self.assertEqual(soup.select_one('#myStuffStatus').text, '')
            self.assertEqual(soup.select_one('#catalogLoadingStatus').text, '')
            self.assertIsNone(soup.select_one('meta[name="robots"]'))
            hub_footer = soup.select_one('footer.site-hub-footer')
            self.assertIsNotNone(hub_footer)
            self.assertIsNone(hub_footer.find_parent(id='closedPanels'))
            self.assertFalse(hub_footer.has_attr('hidden'))
            self.assertFalse(hub_footer.has_attr('data-nosnippet'))
            hub_hrefs = {a['href'] for a in hub_footer.select('.site-hub-links a')}
            expected_hubs = {f'/{sport.id}/' for sport in sports.SPORTS.values()} | {'/guides/', '/about/'}
            self.assertTrue(expected_hubs <= hub_hrefs, hub_hrefs)
        for sport in sports.SPORTS.values():
            with self.subTest(sport=sport.id):
                html = build_report_html({}, {}, sport=sport, generated_at='2026-10-31T10:00:00+00:00')
                soup = check_page(html, f'ShredDeals · {sport.label} deals', sport.page_path,
                                  '.catalog-sport-links a', sport.label)
                robots = soup.select_one('meta[name="robots"]')
                self.assertIsNotNone(robots)
                self.assertEqual(robots['content'], 'noindex, follow')

    def test_closed_homepage_drawers_follow_the_catalog_in_source_order(self):
        with tempfile.TemporaryDirectory() as directory:
            html = publish(Path(directory)).read_text()
            soup = BeautifulSoup(html, 'html.parser')
            self.assertLess(html.index('id="sportTabs"'), html.index('Save current view'))
            drawers = soup.select_one('main + #closedPanels')
            self.assertIsNotNone(drawers)
            self.assertEqual([panel['id'] for panel in drawers.select('section[hidden]')],
                             ['myStuffPanel', 'categoryPanel'])

    def test_category_metadata_uses_published_taxonomy_order_counts_and_versions(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # The just-built output must win over a saved checkout catalog.
            (root/'sale_items_chart.html').write_text('<button data-part="Wheels" data-order="2" data-count="3"></button>'
                '<button data-part="all" data-order="0" data-count="5"></button>'
                '<button data-part="Decks" data-order="1" data-count="2"></button>'
                '<button data-part="No stock" data-order="3" data-count="0"></button>')
            html = publish(root, catalogs={}).read_text()
            metadata = root/'navigation/skate-categories.json'
            entries = json.loads(metadata.read_text())
            self.assertEqual([(x['category'],x['order'],x['count'],x['slug']) for x in entries],
                [('all',0,5,'all'),('Decks',1,2,'deck'),('Wheels',2,3,'wheel'),('No stock',3,0,'no-stock')])
            config = json.loads(BeautifulSoup(html,'html.parser').select_one('#sportConfig').string)
            url = config['sports'][0]['categoriesURL']
            self.assertEqual(url, 'navigation/skate-categories.json?v='+hashlib.sha256(metadata.read_bytes()).hexdigest()[:12])
            self.assertTrue(all('categoriesURL' not in sport for sport in config['sports'][1:]))
            self.assertLess(metadata.stat().st_size, 1024)

    def test_standalone_skate_only_loads_bridge_when_embedded(self):
        html=build_report_html({}, {}, generated_at='2026-10-31T10:00:00+00:00')
        self.assertIn('window.parent!==window&&!window.shredBridgeInstalled',html)
        self.assertIn('bridge.src="navigation/skate-bridge.js"',html)
        self.assertNotIn('id="sportTabs"',html)
        bridge=(HERE/'skate-bridge.js').read_text()
        self.assertIn('if (window.parent === window || window.shredBridgeInstalled) return;',bridge)
        self.assertIn('else send("replace")',bridge)

    def test_checked_in_public_assets_are_current_and_pages_can_serve_them(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);publish(root)
            for relative in ('index.html','navigation/navigation.js','navigation/navigation.css','navigation/skate-bridge.js','navigation/search.js',
                             'navigation/page.css','navigation/mobile.css','navigation/page.js','navigation/sport-filters.js',
                             'discover/view.js','discover/mtb-dirt-jump/index.html','.well-known/ucp-agent.json',
                             *('navigation/'+sport+'-categories.json' for sport in ('skate', *live_catalogs()))):
                self.assertEqual((root/relative).read_bytes(),(site()/relative).read_bytes())
        config=(SOURCE/'_config.yml').read_text()
        self.assertNotIn('  - "index.html"',config)
        self.assertNotIn('  - "navigation"',config)
        # The deploy builds the homepage and navigation/ on every merge and scrape.
        workflow=(SOURCE/'.github/workflows/deploy-pages.yml').read_text()
        self.assertIn('python ci/build_site.py _site',workflow)

    def test_public_demo_survives_republication_without_exposing_internal_files(self):
        import yaml
        with tempfile.TemporaryDirectory() as directory, patch('urllib.request.urlopen', side_effect=AssertionError('no network')):
            root = Path(directory)
            publish(root, catalogs={'mtb': 'mtb/sale_items_chart.html'})
            first = (root/'discover/mtb-dirt-jump/index.html').read_bytes()
            publish(root, catalogs={'mtb': 'mtb/sale_items_chart.html'})
            self.assertEqual(first, (root/'discover/mtb-dirt-jump/index.html').read_bytes())
            soup = BeautifulSoup(first, 'html.parser')
            payload = json.loads(soup.select_one('#exploreData').string)
            self.assertTrue(payload['scope']['demo'])
            self.assertEqual(payload['state']['manifest'], [])
            self.assertEqual(payload['state']['history'], {})
            self.assertIn('DEMO / SAMPLE PRODUCTS', soup.select_one('.preview-note').text)
            config = json.loads(BeautifulSoup((root/'index.html').read_text(), 'html.parser').select_one('#sportConfig').string)
            self.assertEqual(config['defaultSport'], 'skate')
            self.assertEqual(config['exploreScopes'], [{'id': 'mtb-dirt-jump', 'sport': 'mtb', 'catalog': 'discover/mtb-dirt-jump/index.html', 'demo': True}])
            self.assertFalse((root/'explore').exists())
            self.assertFalse(any(root.rglob('*.py')))
        excluded = yaml.safe_load((SOURCE/'_config.yml').read_text())['exclude']
        self.assertIn('explore', excluded)
        self.assertIn('test_explore.py', excluded)
        self.assertNotIn('discover', excluded)
        # Built at deploy (ci/build_site.py), never committed (track 8 step 2).
        for name in ('promo-check.yml', 'scrape-apparel.yml', 'scrape-snowboard.yml', 'scrape-sports.yml', 'scrape.yml'):
            workflow = (SOURCE/'.github/workflows'/name).read_text()
            self.assertNotIn('git add index.html', workflow)
            self.assertNotIn('navigation discover', workflow)

    def test_the_deploy_builds_the_site_after_every_publishing_workflow(self):
        # Track 8 step 2: scrapes commit data only; "Pages - Deploy" builds
        # the pages, homepage and navigation/ when each of them finishes.
        import yaml
        deploy = yaml.safe_load((SOURCE/'.github/workflows/deploy-pages.yml').read_text())
        triggers = deploy[True]['workflow_run']['workflows']
        for name in ('scrape.yml', 'scrape-sports.yml', 'scrape-snowboard.yml', 'scrape-apparel.yml', 'promo-check.yml'):
            workflow = yaml.safe_load((SOURCE/'.github/workflows'/name).read_text())
            self.assertIn(workflow['name'], triggers, name)
            runs = [step.get('run', '') for job in workflow['jobs'].values() for step in job['steps']]
            self.assertFalse([run for run in runs if 'previews.publish' in run or 'python rebuild_page.py' in run], name)
        self.assertFalse((SOURCE/'.github/workflows/rebuild-page.yml').exists())
        steps = [step.get('run', '') for step in deploy['jobs']['deploy']['steps']]
        self.assertLess(steps.index('python ci/build_site.py _site'), steps.index('python landing_pages.py _site'))

        self.assertLess(steps.index('python landing_pages.py _site'), steps.index('python ci/install_analytics.py _site'))

    def test_manual_analytics_counts_only_top_level_pages_once(self):
        from ci.install_analytics import install
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("index.html", "mtb/helmets/index.html", "404.html",
                         "sale_items_chart.html", "mtb/sale_items_chart.html"):
                page = root / name
                page.parent.mkdir(parents=True, exist_ok=True)
                page.write_text("<body></body>")
            install(root)
            install(root)
            for page in root.rglob("*.html"):
                scripts = BeautifulSoup(page.read_text(), "html.parser").select("body script[data-cf-beacon]")
                if page.name == "sale_items_chart.html":
                    self.assertEqual(scripts, [])
                    continue
                self.assertEqual(len(scripts), 1)
                self.assertEqual(scripts[0]["src"], "https://static.cloudflareinsights.com/beacon.min.js")
                self.assertEqual(json.loads(scripts[0]["data-cf-beacon"])["token"],
                                 "12d6efc0a2e3448180adc3bd25239d7d")

    def test_demo_output_rejects_symlinks_and_skate_only_has_no_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            publish(root, catalogs={})
            self.assertFalse((root/'discover').exists())
            (root/'discover').symlink_to(SOURCE/'explore', target_is_directory=True)
            with self.assertRaises(ValueError):
                publish(root, catalogs={'mtb': 'mtb/sale_items_chart.html'})

    def test_search_reporting_is_disabled_only_in_preview_shells(self):
        from page import SEARCH_MISS_API_BASE

        with tempfile.TemporaryDirectory() as directory, patch('page.ALERTS_UI_CONFIG', {}):
            root = Path(directory)
            def config(**kwargs):
                soup = BeautifulSoup(publish(root, catalogs={}, **kwargs).read_text(), 'html.parser')
                return json.loads(soup.select_one('#sportConfig').string)

            self.assertNotIn('searchMissApiBase', config(search_misses=False))
            self.assertEqual(config()['searchMissApiBase'], SEARCH_MISS_API_BASE)

    def test_header_asset_urls_match_current_content_versions(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            soup = BeautifulSoup(publish(root).read_text(), 'html.parser')
            for name, selector, attribute in [('navigation.css', 'link[rel=stylesheet]', 'href'),
                                              ('navigation.js', 'script[src^="navigation/navigation.js?"]', 'src')]:
                version = hashlib.sha256((HERE/name).read_bytes()).hexdigest()[:12]
                self.assertEqual(soup.select_one(selector)[attribute], 'navigation/' + name + '?v=' + version)
            config = json.loads(soup.select_one('#sportConfig').string)
            engine = hashlib.sha256((root / 'navigation/search.js').read_bytes()).hexdigest()[:12]
            self.assertEqual(config['searchEngine'], 'navigation/search.js?v=' + engine)
            self.assertIsNotNone(soup.select_one(f'script[src="{config["searchEngine"]}"][defer]'))
            self.assertEqual(config['bridgeVersion'], hashlib.sha256((HERE/'skate-bridge.js').read_bytes()).hexdigest()[:12])

    def test_category_navigation_is_one_browse_row_without_static_category_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            soup = BeautifulSoup(publish(Path(directory)).read_text(), 'html.parser')
            browse = soup.select_one('.browse-nav')
            self.assertTrue(browse.select_one('#sportTabs'))
            self.assertTrue(browse.select_one('#categoryToggle[aria-controls="categoryPanel"]'))
            self.assertEqual(soup.select('#categoryChoices button'), [])
            self.assertEqual(soup.select_one('#categoryCount').text, '')
            self.assertFalse(soup.select('.top-row #sportTabs'))

    def test_publish_rejects_symlink_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'index.html').symlink_to(SOURCE/'sale_items_chart.html')
            with self.assertRaises(ValueError):publish(root)


if __name__=='__main__':unittest.main()
