"""Install Cloudflare Web Analytics only in the final GitHub Pages artifact."""
from pathlib import Path
import sys

BEACON = """<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "12d6efc0a2e3448180adc3bd25239d7d"}'></script><!-- End Cloudflare Web Analytics -->"""


def install(site):
    for page in site.rglob("*.html"):
        # The shell owns the page view. Sport catalogs run in iframes and
        # redirect standalone visitors to the shell.
        if page.name == "sale_items_chart.html":
            continue
        html = page.read_text(encoding="utf-8")
        if BEACON in html:
            continue
        before, end, after = html.rpartition("</body>")
        if not end or "data-cf-beacon" in html:
            raise ValueError(f"Check analytics placement in {page}")
        page.write_text(before + BEACON + "\n" + end + after, encoding="utf-8")


if __name__ == "__main__":
    install(Path(sys.argv[1]))
