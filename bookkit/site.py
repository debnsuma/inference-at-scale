"""Finish the rendered site: show the sections of the open chapter in the left-hand index.

    python -m bookkit.site book/_book

Quarto's book sidebar shows chapter titles only. This lists the section headings under the
chapter being read, and numbers the front page 0 so it sits in line with the chapters.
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
    pages = sorted(p for p in site.glob("*.html") if p.name != "print.html")
    for page in pages:
        visible = TAG.sub(" ", re.sub(r"<(script|style|pre).*?</\1>", " ", page.read_text(), flags=re.S))
        for mark in ("$$", "{{<", ">}}", "?var:", "?@"):
            if mark in visible:
                at = visible.index(mark)
                raise SystemExit(f"{page.name}: unrendered markup near: "
                                 f"{' '.join(visible[max(0, at - 80):at + 40].split())!r}")
    index = {p.name: sections(p) for p in pages}
    for page in pages:
        html = page.read_text()
        if 'class="ias-sections"' in html:
            continue

        def add(match, current=page.name):
            target, link = match.group(2), match.group(1)
            if target == "index.html":
                link = link.replace('<span class="menu-text">', '<span class="menu-text">'
                                    '<span class="chapter-number">0</span>&nbsp; ', 1)
            items = index.get(target, [])
            if target != current or not items:
                return link
            links = "".join(f'<li><a href="#{a}">{t}</a></li>' for a, t in items)
            return f'{link}<ul class="ias-sections here">{links}</ul>'

        page.write_text(LINK.sub(add, html))
    total = sum(len(v) for v in index.values())
    print(f"indexed {total} sections across {len(pages)} pages")
    if not total:
        raise SystemExit("no sections found: has Quarto changed its heading markup?")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "book/_book"))
