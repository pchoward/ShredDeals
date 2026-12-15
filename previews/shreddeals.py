"""Build an isolated ShredDeals prototype from the existing public Skate page."""
import argparse
import ast
import hashlib
import inspect
from html import escape
import json
from pathlib import Path
import re
import shutil

from sports.site import CLOUDFLARE_BEACON, TAGLINE, metadata, sport_link

# TEMPORARY: AvantLink website ownership check (application 1699709).
# Remove this tag and its script-src host once the owner confirms AvantLink
# has authenticated the site.
AVANTLINK_VERIFICATION_HOST = 'https://classic.avantlink.com'
# AvantLink's verifier looks for its tag exactly as supplied (http:// and a
# literal &), so keep it byte for byte. The CSP still allows only the https
# host, so browsers don't load this http script; only the verifier reads it.
AVANTLINK_VERIFICATION = (
    '<script type="text/javascript" src="http://classic.avantlink.com/affiliate_app_confirm.php'
    '?mode=js&authResponse=87d015cc96190d4f791b7c1644407ef4075b2957"></script>'
)

SOURCE = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent


def load_config(path):
    config = json.loads(Path(path).read_text())
    ids = []
    for sport in config['sports']:
        sid = sport['id']
        if not re.fullmatch(r'[a-z]+', sid) or sid in ids:
            raise ValueError('Sport IDs must be unique lowercase tokens')
        ids.append(sid)
        if sid != 'skate' and sport.get('catalog'):
            raise ValueError('This prototype has a Skate catalog only')
        if sid == 'skate' and sport.get('catalog') != 'skate/sale_items_chart.html':
            raise ValueError('Skate must use the copied local catalog')
    if config.get('defaultSport') not in ids or 'skate' not in ids:
        raise ValueError('Unknown default sport or missing Skate')
    return config


def skate_query_keys():
    """Reuse the production decoder's key contract instead of maintaining a fork."""
    import query_state
    tree = ast.parse(inspect.getsource(query_state.decode_query))
    keys = set(query_state.RETIRED_VISIT_PARAMS)
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and node.left.id == 'key':
            keys.update(value.value for value in node.comparators if isinstance(value, ast.Constant) and isinstance(value.value, str))
    return sorted(keys)


def asset_version(name):
    return hashlib.sha256((HERE/name).read_bytes()).hexdigest()[:12]


def render_shell(config, asset_prefix='', *, publisher_pages=True):
    config = dict(config, bridgeVersion=asset_version('skate-bridge.js'))
    template = (HERE/'shell.html').read_text()
    template = template.replace('href="navigation.css"', f'href="{asset_prefix}navigation.css?v={asset_version("navigation.css")}"')
    if config.get('searchEngine'):
        template = template.replace('<script src="navigation.js', '<script src="' +
                                    escape(config['searchEngine'], quote=True) +
                                    '" defer></script><script src="navigation.js')
    template = template.replace('src="navigation.js"', f'src="{asset_prefix}navigation.js?v={asset_version("navigation.js")}"')
    production = config.get('production')
    links = [
        (sport['id'], sport['label'],
         sport.get('catalog') or f"?sport={sport['id']}")
        for sport in config['sports']
    ]
    current = config['defaultSport']
    template = template.replace('__SPORT_LINKS__', ''.join(
        sport_link(*link, current, tab=True) for link in links
    )).replace('__NOSCRIPT_LINKS__', ' · '.join(sport_link(*link, current) for link in links))
    if production:
        template = template.replace(
            "script-src 'self'; connect-src 'self';",
            "script-src 'self' https://static.cloudflareinsights.com "
            f"{AVANTLINK_VERIFICATION_HOST}; connect-src 'self' https://cloudflareinsights.com;",
            1,
        )
        template = template.replace('</head>', AVANTLINK_VERIFICATION + '</head>', 1)
        template = template.replace('<span class="preview-badge">Development prototype</span>', '')
        if publisher_pages:
            template = template.replace(
                '<!-- publisher-navigation -->',
                '<footer><nav class="publisher-links" aria-label="About ShredDeals">'
                '<a href="/about/">About</a><a href="/how-it-works/">How it works</a>'
                '<a href="/guides/">Guides</a><a href="/contact/">Contact</a>'
                '<a href="/privacy/">Privacy</a><a href="/terms/">Terms</a>'
                '<a href="/affiliate-disclosure/">Affiliate disclosure</a></nav></footer>',
            )
        template = template.replace('</body>', CLOUDFLARE_BEACON + '</body>', 1)
    template = template.replace('<!-- publisher-navigation -->', '')
    template = template.replace('__TAGLINE__', f'<h1 class="site-tagline">{escape(TAGLINE)}</h1>' if production
                                else '<h1 class="sr-only">ShredDeals</h1>')
    home_description = (
        'ShredDeals tracks daily deals, price history, and all-time lows across '
        'specialty skate, ski, snowboard, MTB, and BMX shops — filtered by real gear specs.'
    )
    home_metadata = (
        '<title>ShredDeals · Gear on sale</title>\n'
        f'<meta name="description" content="{escape(home_description)}">\n'
        '<meta property="og:title" content="ShredDeals · Gear on sale">\n'
        f'<meta property="og:description" content="{escape(home_description)}">\n'
        '<meta property="og:type" content="website">\n'
        '<meta property="og:url" content="https://shreddeals.com/">\n'
        '<link rel="canonical" href="https://shreddeals.com/">\n'
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
        '<link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">\n'
        '<link rel="icon" href="/favicon.ico" sizes="any">\n'
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite",'
        '"name":"ShredDeals","url":"https://shreddeals.com/"}</script>'
    )
    template = template.replace('__METADATA__', home_metadata if production else '<title>ShredDeals development preview</title>')
    payload = json.dumps(config).replace('<', '\\u003c')
    return template.replace('__CONFIG__', payload)


def build(output, source=SOURCE, config_path=HERE/'sports.json'):
    source = Path(source).resolve()
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise ValueError('Use a new output directory; existing paths are not overwritten')
    output = output.resolve()
    if output.is_relative_to(SOURCE) or output.is_relative_to(source):
        raise ValueError('Preview output must be outside the checkout/input directory')
    config = load_config(config_path)
    config['skateQueryKeys'] = skate_query_keys()
    page = source/'sale_items_chart.html'
    history = source/'history.json'
    html = page.read_text()
    if '<body>' not in html or not history.is_file():
        raise ValueError('Saved public page and history.json are required')
    # Approved shared catalog assets live under navigation/. Refuse any other
    # local script or link rather than silently dropping unknown dependencies.
    approved_nav = {f'navigation/{name}' for name in ('page.css', 'mobile.css', 'page.js', 'sport-filters.js', 'search.js')}
    approved_data = {'history.json', 'catalog.json', 'technical.json', 'sections.json'}
    local_scripts = [ref.split('?', 1)[0] for ref in re.findall(r'<script[^>]*\ssrc=["\'](?!https?://)([^"\']+)', html, re.I)]
    local_links = [ref.split('?', 1)[0] for ref in re.findall(r'<link[^>]*\shref=["\'](?!https?://|data:|#)([^"\']+)', html, re.I)]
    referenced_nav = {ref for ref in (*local_scripts, *local_links) if ref in approved_nav}
    if any(ref not in approved_nav for ref in local_scripts) or any(ref not in approved_data and ref not in approved_nav for ref in local_links):
        raise ValueError('New local asset dependencies need review before copying')
    for ref in referenced_nav:
        if not (source / ref).is_file():
            raise ValueError(f'Missing referenced local asset: {ref}')
    output.mkdir(parents=True)
    (output/'skate').mkdir()
    policy = '<meta http-equiv="Content-Security-Policy" content="connect-src &apos;self&apos;; form-action &apos;none&apos;; frame-src &apos;none&apos;; script-src &apos;self&apos; &apos;unsafe-inline&apos;">'
    html = re.sub(r'<script\b[^>]*src=["\']https://static\.cloudflareinsights\.com/[^>]*>\s*</script>', '', html, flags=re.I)
    if referenced_nav:
        (output / 'navigation').mkdir(exist_ok=True)
        for ref in sorted(referenced_nav):
            shutil.copyfile(source / ref, output / ref)
        html = re.sub(r'(\b(?:href|src)=["\'])(navigation/)', r'\1../\2', html)
    html = html.replace('<head>', '<head>'+policy+'<script src="../skate-bridge.js"></script>', 1)
    (output/'skate/sale_items_chart.html').write_text(html)
    shutil.copyfile(history, output/'skate/history.json')
    for name in ('catalog.json', 'technical.json', 'sections.json'):
        sibling = source / name
        if sibling.is_file():
            shutil.copyfile(sibling, output / 'skate' / name)
    for name in ('navigation.js','navigation.css','skate-bridge.js'):
        shutil.copyfile(HERE/name, output/name)
    (output/'index.html').write_text(render_shell(config))
    manifest = {'development_only':True, 'source_page_sha256':hashlib.sha256(page.read_bytes()).hexdigest(),
                'source_history_sha256':hashlib.sha256(history.read_bytes()).hexdigest(),
                'catalogs':{'skate':'saved public catalog','bmx':None,'ski':None,'mtb':None},
                'note':'No production rendering, scraping, state updates, or delivery; only local preview files.'}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return output/'index.html'


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--source-dir',type=Path,default=SOURCE)
    parser.add_argument('--config',type=Path,default=HERE/'sports.json')
    args=parser.parse_args(argv)
    try:
        preview=build(args.output_dir,args.source_dir,args.config)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(f'Preview HTML: {preview}')
    print('Serve this output directory with a static HTTP server for working charts and shared URL history.')
    return 0


if __name__=='__main__':raise SystemExit(main())
