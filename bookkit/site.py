"""Finish the rendered site: list every chapter's sections in the left-hand index.

    python -m bookkit.site book/_book

Quarto's book sidebar shows chapter titles only. This adds the section headings under each
chapter, on every page, so a reader can see what the whole book covers at a glance.
"""

from __future__ import annotations

import re
import sys
from html import unescape
from pathlib import Path

HEADING = re.compile(r'<h2[^>]*data-anchor-id="([^"]+)"[^>]*>(.*?)</h2>', re.S)
LINK = re.compile(r'(<a href="\./([^"#]+\.html)" class="sidebar-item-text sidebar-link[^"]*">.*?</a>\s*</div>)',
                  re.S)
NUMBER = re.compile(r'<span class="header-section-number">.*?</span>', re.S)
TAG = re.compile(r"<[^>]+>")


def sections(page: Path) -> list[tuple[str, str]]:
    out = []
    for anchor, inner in HEADING.findall(page.read_text()):
        title = unescape(TAG.sub("", NUMBER.sub("", inner))).strip()
        if title:
            out.append((anchor, title))
    return out


def main(site: Path) -> None:
    pages = sorted(site.glob("*.html"))
    index = {p.name: sections(p) for p in pages}
    for page in pages:
        html = page.read_text()
        if 'class="ias-sections"' in html:
            continue

        def add(match, current=page.name):
            target = match.group(2)
            items = index.get(target, [])
            if not items:
                return match.group(1)
            links = "".join(f'<li><a href="./{target}#{a}">{t}</a></li>' for a, t in items)
            here = " here" if target == current else ""
            return f'{match.group(1)}<ul class="ias-sections{here}">{links}</ul>'

        page.write_text(LINK.sub(add, html))
    total = sum(len(v) for v in index.values())
    print(f"indexed {total} sections across {len(pages)} pages")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "book/_book"))
