"""A small drawing kit. A figure builder describes tensors, operations and wires; the look
comes from theme.py. Tensors are drawn to scale and carry the colour of their dimensions."""

from __future__ import annotations

from contextlib import contextmanager
from html import escape

from bookkit.theme import FIGURE_CSS, css_variables

ROW = 12  # height of one token row
UNIT = {"S": 84, "D": 144, "d": 96, "1": ROW}  # drawn size of each dimension


class Fig:
    def __init__(self, width: float, height: float, label: str):
        self.w, self.h, self.label = width, height, label
        self.o: list[str] = []

    # text and wires
    def text(self, x, y, t, cls="f-lbl", anchor="start"):
        self.o.append(f'<text x="{x:g}" y="{y:g}" class="{cls}" text-anchor="{anchor}">{escape(str(t))}</text>')

    def wire(self, pts, arrow=True):
        d = " ".join(f"{x:g},{y:g}" for x, y in pts)
        end = ' marker-end="url(#f-ah)"' if arrow else ""
        self.o.append(f'<polyline class="f-wire" points="{d}"{end}/>')

    def rect(self, x, y, w, h, cls="f-box", rx=0):
        self.o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx}" class="{cls}"/>')

    def line(self, x1, y1, x2, y2, cls):
        self.o.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="{cls}"/>')

    # building blocks
    def tensor(self, x, y, wdim, hdim, name="", *, rows=None, cached=0, stack=False,
               name_pos="top", wl_dx=0.0, causal=False, hl="left"):
        """A tensor with height `hdim` and width `wdim`, top-left corner at (x, y).

        rows: how many token rows to draw (defaults to 7 for S, 1 otherwise).
        cached: the first `cached` rows are tinted as coming from the cache.
        stack: draw two offset copies behind, meaning one of these per head.
        causal: grey out the upper triangle, for an (S, S) score matrix.
        Returns (x, y, w, h).
        """
        w, h = UNIT[wdim], UNIT[hdim]
        rows = rows or (7 if hdim == "S" else 1)
        h = rows * ROW if hdim == "S" else h
        if stack:
            for k in (2, 1):
                self.rect(x + 5 * k, y - 5 * k, w, h, "f-shadow")
        rh = h / rows
        cols = 7 if wdim == "S" else 8
        for r in range(rows):
            if causal:
                cw = w / cols
                for c in range(cols):
                    self.rect(x + c * cw, y + r * rh, cw, rh, "f-cell mask" if c > r else "f-cell cached")
            else:
                self.rect(x, y + r * rh, w, rh, "f-cell cached" if r < cached else "f-cell")
        if not causal:
            for c in range(1, cols):
                self.line(x + c * w / cols, y, x + c * w / cols, y + h, "f-gridline")
        for x1, y1, x2, y2, dim in ((x, y, x + w, y, wdim), (x, y + h, x + w, y + h, wdim),
                                    (x, y, x, y + h, hdim), (x + w, y, x + w, y + h, hdim)):
            self.line(x1, y1, x2, y2, f"f-edge e{dim}")
        self.text(x + w / 2 + wl_dx, y + h + 16, wdim, f"f-dim d{wdim}", "middle")
        if h > ROW and hl == "left":
            self.text(x - 9, y + h / 2 + 5, hdim, f"f-dim d{hdim}", "end")
        elif h > ROW:
            self.text(x + w + (20 if stack else 9), y + h / 2 + 5, hdim, f"f-dim d{hdim}")
        if name:
            # The name is a dark tag, so it can never be read as one of the coloured dimensions.
            if name_pos == "top":
                self.tag(x + w / 2, y - (28 if stack else 24), name, "middle")
            elif name_pos == "left":
                self.tag(x - 8, y if h > ROW else y + h / 2 - 9, name, "end")
            else:
                self.tag(x + w + (18 if stack else 8), y + h / 2 - 9, name, "start")
        return x, y, w, h

    def tag(self, x, y, label, anchor="start"):
        """A name tag with its top edge at y, anchored at x."""
        w = 7.6 * len(label) + 14
        left = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
        self.rect(left, y, w, 18, "f-tag")
        self.text(left + w / 2, y + 13, label, "f-taglbl", "middle")

    def op(self, cx, cy, label, w=110, h=34):
        self.rect(cx - w / 2, cy - h / 2, w, h, "f-op")
        self.text(cx, cy + 4.5, label, "f-mono", "middle")

    def box(self, x, y, w, h, title, sub="", cls="f-box", big=False):
        self.rect(x, y, w, h, cls)
        self.text(x + w / 2, y + (h / 2 - 3 if sub else h / 2 + 5), title,
                  "f-lbl head" if big else "f-lbl", "middle")
        if sub:
            self.text(x + w / 2, y + h / 2 + 16, sub, "f-lbl mute" if big else "f-lbl small mute",
                      "middle")

    def badge(self, x, y, n):
        self.o.append(f'<circle cx="{x:g}" cy="{y:g}" r="10" class="f-badge"/>')
        self.text(x, y + 4.5, n, "f-badgelbl", "middle")

    def swatch(self, x, y, cls, label):
        self.rect(x, y - 11, 14, 14, cls)
        self.o.append(f'<rect x="{x:g}" y="{y-11:g}" width="14" height="14" fill="none" stroke="var(--ink)" stroke-width="1"/>')
        self.text(x + 22, y + 1, label, "f-lbl small")

    @contextmanager
    def step(self, n):
        """Everything drawn inside belongs to block n, which the code panel links to."""
        self.o.append(f'<g class="ias-blk" data-step="{n}" tabindex="0" role="button" aria-label="block {n}">')
        yield
        self.o.append("</g>")

    # output
    def inline(self) -> str:
        defs = ('<defs><marker id="f-ah" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto">'
                '<path d="M0,0 L9,4 L0,8 Z" class="f-head"/></marker></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w:g} {self.h:g}" role="img" '
                f'aria-label="{escape(self.label)}">{defs}' + "".join(self.o) + "</svg>")

    def standalone(self) -> str:
        style = f"<style>{css_variables()}{FIGURE_CSS}</style>"
        bg = f'<rect width="{self.w:g}" height="{self.h:g}" fill="var(--bg)"/>'
        return self.inline().replace("<defs>", style + bg + "<defs>", 1)
