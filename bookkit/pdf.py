"""Make one PDF of the whole book from the rendered pages.

    python -m bookkit.pdf book

The chapters are joined into a single print page (title, contents, then every chapter) and
printed with a headless Chrome, so the PDF keeps the fonts, the colours and the vector figures
of the site. It is printed twice: the first pass shows which page each chapter and section
lands on, and the second pass writes those page numbers into the contents. Every contents
entry is a link, pages are numbered, and headings become the PDF's bookmarks.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from html import escape, unescape
from pathlib import Path

import yaml
from pypdf import PdfReader

MAIN = re.compile(r"<main[^>]*>(.*)</main>", re.S)
HEAD = re.compile(r"<head>(.*?)</head>", re.S)
H2 = re.compile(r'<h2[^>]*data-anchor-id="([^"]+)"[^>]*>(.*?)</h2>', re.S)
TITLE = re.compile(r'<h1 class="title">(.*?)</h1>', re.S)
TAG = re.compile(r"<[^>]+>")
CHROMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]

PRINT_CSS = """
@page { size: A4; margin: 18mm 15mm 20mm;
  @top-center { content: "BOOK_TITLE"; font-family: "JetBrains Mono", monospace; font-size: 7.5pt; color: #5E5E5A; }
  @bottom-center { content: counter(page); font-family: "JetBrains Mono", monospace; font-size: 8.5pt; color: #111; } }
@page :first { @top-center { content: none; } @bottom-center { content: none; } }
html, body { background: #fff !important; zoom: 1 !important; font-size: 10.5pt; }
body { max-width: none; margin: 0; padding: 0; }
.ias-hint, .quarto-title-meta, .nav-page, #quarto-search { display: none !important; }
.pdf-chapter { break-before: page; }
.pdf-chapter h1 { font-size: 26pt; font-weight: 800; line-height: 1.1; margin: 0 0 0.6rem; }
h2 { break-after: avoid; margin-top: 1.8rem; }
h3, .ias-cap { break-after: avoid; }
.ias-panel, .ias-panel.code-wide, .ias-panel.even { display: block; }
.ias-panel .ias-fig { max-width: 78%; margin: 0 auto 12px; }
.ias-figure, .ias-card, table, .callout, div.sourceCode, figure { break-inside: avoid; }
.ias-card, .ias-figure, table, .callout, div.sourceCode { box-shadow: 3px 3px 0 var(--ink); }
.ias-figure { max-width: 92%; }
.ias-listing { font-size: 7.6pt; overflow: visible; }
.ias-term pre { font-size: clamp(5.6pt, calc((100cqw - 2.1rem) / (var(--cols, 60) * 0.61)), 7.2pt); white-space: pre-wrap; }
.ias-controls { display: none !important; }
.ias-frames { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.ias-frame { display: block !important; break-inside: avoid; border: 1px solid var(--grid); padding: 6px; }
.ias-framecap-print { display: block; font-size: 8pt; margin: 4px 0 0; color: var(--ink); }
.ias-anim { break-inside: auto; }
.ias-line { white-space: pre-wrap; min-width: 0; }
.ias-src { overflow-wrap: anywhere; }
pre.sourceCode { white-space: pre-wrap; font-size: 8pt; }
table { font-size: 8.5pt; width: 100%; display: table; white-space: normal; }
.callout-collapse { display: block !important; height: auto !important; }
.pdf-title { height: 245mm; display: flex; flex-direction: column; justify-content: center; }
.pdf-title h1 { font-family: var(--font-display); font-size: 44pt; font-weight: 800; line-height: 1.02; margin: 0; }
.pdf-title .sub { font-size: 15pt; color: var(--mute); margin: 1.2rem 0 2.4rem; max-width: 30em; }
.pdf-title .by { font-family: var(--font-mono); font-size: 11pt; border-left: 5px solid var(--accent); padding-left: 0.8rem; }
.pdf-contents { break-before: page; }
.pdf-contents h1 { font-family: var(--font-display); font-size: 26pt; font-weight: 800; }
.pdf-contents a { text-decoration: none; color: var(--ink); display: flex; align-items: baseline; gap: 0.5rem; }
.pdf-contents a:hover { background: none; }
.pdf-contents .dots { flex: 1; border-bottom: 1.5px dotted var(--mute); transform: translateY(-0.25em); }
.pdf-contents .pg { font-family: var(--font-mono); font-size: 9pt; min-width: 1.6em; text-align: right; }
.pdf-contents .ch { font-family: var(--font-display); font-weight: 600; font-size: 13pt; margin: 1.1rem 0 0.2rem; }
.pdf-contents .ch .no { font-family: var(--font-mono); color: var(--accent); margin-right: 0.2rem; }
.pdf-contents ul { list-style: none; margin: 0; padding-left: 1.6rem; border-left: 2px solid var(--ink); }
.pdf-contents li { font-size: 10pt; line-height: 1.7; }
"""


def find_chrome() -> str | None:
    for name in [os.environ.get("CHROME", "")] + CHROMES:
        if name and (shutil.which(name) or Path(name).exists()):
            return shutil.which(name) or name
    return None


def text(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(TAG.sub("", html))).strip()


def main(book: Path) -> None:
    config = yaml.safe_load((book / "_quarto.yml").read_text())["book"]
    site = book / "_book"
    stems = [Path(c).stem for c in config["chapters"]]
    head = HEAD.search((site / "index.html").read_text()).group(1)
    head = re.sub(r"<title>.*?</title>", f"<title>{escape(config['title'])}</title>", head, flags=re.S)

    chapters, contents = [], []
    for number, stem in enumerate(stems):
        body = MAIN.search((site / f"{stem}.html").read_text()).group(1)
        # Make every id unique across the joined chapters, and turn links between pages
        # into links inside this one document.
        body = re.sub(r'(?<![-\w])id="([^"]+)"', rf'id="{stem}--\1"', body)
        body = re.sub(r'href="#([^"]+)"', rf'href="#{stem}--\1"', body)
        body = re.sub(r'href="(?:\./)?([\w-]+)\.html#([^"]+)"', r'href="#\1--\2"', body)
        body = re.sub(r'href="(?:\./)?([\w-]+)\.html"', r'href="#\1--top"', body)
        title = TITLE.search(body)
        name = text(re.sub(r'<span class="chapter-number">.*?</span>', "", title.group(1))) if title else stem
        if number == 0:
            name = "Start here"
        body = re.sub(r"<header.*?</header>", "", body, count=1, flags=re.S)
        body = re.sub(r"<h1[^>]*>.*?</h1>", "", body, count=1, flags=re.S) if number == 0 else body
        sections = [(a, text(re.sub(r'<span class="header-section-number">.*?</span>', "", t)))
                    for a, t in H2.findall(body)]
        chapters.append(f'<section class="pdf-chapter" id="{stem}--top">'
                        f'<h1><span class="header-section-number">{number}</span> {escape(name)}</h1>'
                        f"{body}</section>")
        def entry(target: str, label: str) -> str:
            return (f'<a href="#{target}">{label}<span class="dots"></span>'
                    f'<span class="pg">{{{{{target}}}}}</span></a>')

        items = "".join(f"<li>{entry(f'{stem}--{a}', escape(t))}</li>" for a, t in sections)
        head_label = f'<span class="no">{number}</span>{escape(name)}'
        contents.append(f'<div class="ch">{entry(f"{stem}--top", head_label)}</div><ul>{items}</ul>')

    css = PRINT_CSS.replace("BOOK_TITLE", config["title"])
    page = (f'<!DOCTYPE html><html lang="en"><head>{head}<style>{css}</style></head><body>'
            f'<div class="pdf-title"><h1>{escape(config["title"])}</h1>'
            f'<div class="sub">{escape(config.get("subtitle", ""))}</div>'
            f'<div class="by">{escape(config.get("author", ""))}</div></div>'
            f'<div class="pdf-contents"><h1>Contents</h1>{"".join(contents)}</div>'
            f'{"".join(chapters)}</body></html>')
    joined = site / "print.html"
    slot = re.compile(r"\{\{([\w-]+)\}\}")

    out = site / (config["title"].replace(" ", "-") + ".pdf")
    chrome = find_chrome()
    if not chrome:
        message = "no Chrome or Chromium found, so the PDF was not made (set CHROME to its path)"
        if os.environ.get("REQUIRE_PDF"):
            raise SystemExit(message)
        print("warning: " + message)
        joined.write_text(slot.sub("", page))
        return

    def print_pdf(html: str) -> PdfReader:
        joined.write_text(html)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
                        "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        "--virtual-time-budget=20000", f"--print-to-pdf={out}",
                        joined.resolve().as_uri()], check=True, capture_output=True)
        return PdfReader(out)

    first = print_pdf(slot.sub("00", page))  # pass 1: same layout, placeholder numbers
    where = {name.lstrip("/"): first.get_destination_page_number(dest) + 1
             for name, dest in first.named_destinations.items()}
    missing = [t for t in slot.findall(page) if t not in where]
    if missing:
        raise SystemExit(f"the PDF has no destination for {missing[:3]}: contents links would be dead")
    final = print_pdf(slot.sub(lambda m: str(where[m.group(1)]), page))  # pass 2: real numbers
    links = sum(len(p.get("/Annots") or []) for p in final.pages[:10])
    print(f"wrote {out.relative_to(book.parent)}: {len(final.pages)} pages, "
          f"{len(slot.findall(page))} contents entries, {links} links on the opening pages")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "book"))
