"""Print a Shopify product's option names and variant values; read-only.

For checking how a store writes sizes before changing its reader (Wave C
C-C3: shoe sizes at Exodus and Kinetic came out empty).

    python -m audit.variant_options URL [URL ...] [--summary FILE]
"""

import argparse
import json
import sys
from urllib import robotparser
from urllib.parse import urljoin, urlparse

from audit.store_probe import USER_AGENT, _get


def describe(url):
    parts = urlparse(url)
    base = f"{parts.scheme}://{parts.netloc}/"
    handle = parts.path.rstrip("/").split("/products/")[-1]
    feed = urljoin(base, f"products/{handle}.json")
    status, text = _get(urljoin(base, "robots.txt"), "text/plain")
    robots = robotparser.RobotFileParser()
    robots.parse(text.splitlines() if status == 200 else [])
    if not robots.can_fetch(USER_AGENT, feed):
        return [f"### {url}", "robots.txt disallows the product feed; skipped.", ""]
    status, body = _get(feed, "application/json")
    if status != 200:
        return [f"### {url}", f"status {status}", ""]
    product = json.loads(body).get("product") or {}
    lines = [f"### {product.get('title')} ({url})",
             f"options: {[option.get('name') for option in product.get('options') or []]}"]
    for variant in (product.get("variants") or [])[:12]:
        lines.append(f"- option1={variant.get('option1')!r} option2={variant.get('option2')!r} "
                     f"option3={variant.get('option3')!r} title={variant.get('title')!r} "
                     f"price={variant.get('price')} compare={variant.get('compare_at_price')}")
    lines.append("")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--summary")
    args = parser.parse_args(argv)
    lines = []
    for url in args.urls:
        lines.extend(describe(url))
    print("\n".join(lines))
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
