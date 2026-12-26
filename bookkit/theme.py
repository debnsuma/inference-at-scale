"""The house style in one place. Figures, charts, code and pages all read these tokens."""

import json

TOKENS = {
    "bg": "#FAFAF7",
    "surface": "#F1F0EA",
    "ink": "#111111",
    "mute": "#5E5E5A",
    "accent": "#E08A00",
    "accent-soft": "#FFE7B8",
    "cached": "#FFD37A",
    "waste": "#E4E2D8",
    "grid": "#D8D6CC",
    "white": "#FFFFFF",
    # One colour per dimension letter, the same in figures, equations, prose and code comments.
    "dim-S": "#D6336C",  # tokens so far
    "dim-D": "#1971C2",  # model width
    "dim-H": "#7048E8",  # heads
    "dim-d": "#0C8599",  # head width
    "dim-L": "#8D5524",  # layers
    "dim-V": "#2F9E44",  # vocabulary
    "dim-B": "#495057",  # batch
    "dim-1": "#9A9A94",  # a single item
    "dim-P": "#C2410C",  # parameters
    "dim-G": "#5C940D",  # GPUs
    # Syntax colours for code listings.
    "syn-kw": "#B4307A",
    "syn-fn": "#1971C2",
    "syn-str": "#2F7D32",
    "syn-num": "#B35C00",
    "syn-com": "#7A7A72",
    "syn-self": "#7048E8",
}

FONTS = {
    "display": '"Bricolage Grotesque", "Inter", system-ui, sans-serif',
    "body": '"Inter", system-ui, sans-serif',
    "mono": '"JetBrains Mono", ui-monospace, Menlo, monospace',
}

DIMS = {
    "S": "tokens in the sequence so far",
    "D": "model width: the length of one token's vector",
    "H": "attention heads",
    "d": "head width, D / H",
    "L": "layers",
    "V": "vocabulary size",
    "B": "batch: sequences processed together",
    "1": "a single item",
    "P": "parameters in the model",
    "G": "GPUs working together",
}


def css_variables() -> str:
    lines = [f"  --{k}: {v};" for k, v in TOKENS.items()]
    lines += [f"  --font-{k}: {v};" for k, v in FONTS.items()]
    return ":root {\n" + "\n".join(lines) + "\n}\n"


# Styles every figure needs. Used inline by the book and embedded in standalone SVG files.
FIGURE_CSS = """
.f-wire { fill: none; stroke: var(--ink); stroke-width: 1.4; }
.f-head { fill: var(--ink); }
.f-panel { fill: var(--surface); stroke: var(--ink); stroke-width: 1; stroke-dasharray: 6 4; }
.f-cell { fill: var(--white); stroke: var(--grid); stroke-width: 0.8; }
.f-cell.cached { fill: var(--cached); }
.f-cell.waste { fill: var(--waste); }
.f-cell.hot { fill: var(--accent); }
.f-cell.mask { fill: var(--surface); }
.f-gridline { stroke: var(--grid); stroke-width: 0.6; }
.f-edge { stroke-width: 2.6; stroke-linecap: square; }
.f-shadow { fill: var(--white); stroke: var(--ink); stroke-width: 0.8; }
.f-lbl { font-family: var(--font-display); font-size: 14px; fill: var(--ink); }
.f-lbl.small { font-size: 13px; }
.f-lbl.head { font-size: 17px; font-weight: 600; }
.f-lbl.mute { fill: var(--mute); }
.f-lbl.big { font-size: 22px; font-weight: 700; }
.f-mono { font-family: var(--font-mono); font-size: 13px; fill: var(--ink); }
.f-dim { font-family: var(--font-body); font-style: italic; font-weight: 700; font-size: 15px; }
.f-op { fill: var(--white); stroke: var(--ink); stroke-width: 1.4; }
.f-box { fill: var(--white); stroke: var(--ink); stroke-width: 1.4; }
.f-box.soft { fill: var(--surface); }
.f-tag { fill: var(--ink); }
.f-taglbl { font-family: var(--font-mono); font-size: 12px; font-weight: 600; fill: var(--bg); }
.f-box.dark { fill: var(--ink); }
.f-lbl.inv { fill: var(--bg); }
.f-chip { fill: var(--white); stroke: var(--ink); stroke-width: 1.4; }
.f-chip.hot { fill: var(--accent); }
.f-chip.ghost { fill: none; stroke: var(--mute); stroke-dasharray: 4 3; }
.f-badge { fill: var(--ink); }
.f-badgelbl { font-family: var(--font-mono); font-size: 12px; font-weight: 600; fill: var(--bg); }
.f-axis { stroke: var(--ink); stroke-width: 1.2; }
.f-rule { stroke: var(--grid); stroke-width: 1; stroke-dasharray: 3 4; }
.f-tick { font-family: var(--font-mono); font-size: 11.5px; fill: var(--mute); }
.f-tick.strong { fill: var(--ink); font-weight: 600; paint-order: stroke; stroke: var(--white); stroke-width: 4px; stroke-linejoin: round; }
.f-series { fill: none; stroke-width: 2.6; }
.f-series.a { stroke: var(--ink); } .f-series.b { stroke: var(--accent); }
.f-dot.a { fill: var(--ink); } .f-dot.b { fill: var(--accent); }
.f-bar { fill: var(--accent); stroke: var(--ink); stroke-width: 1.4; }
.f-bar.ink { fill: var(--ink); }
""" + "".join(
    f".f-edge.e{k} {{ stroke: var(--dim-{k}); }} .f-dim.d{k} {{ fill: var(--dim-{k}); }}\n"
    for k in DIMS
)


def page_head() -> str:
    """Fonts, colour tokens, figure styles and coloured maths letters for every page."""
    macros = {f"d{k}": f"\\textcolor{{{TOKENS[f'dim-{k}']}}}{{{k}}}" for k in "SDHdLVBPG"}
    macros["dHkv"] = f"\\textcolor{{{TOKENS['dim-H']}}}{{H_{{kv}}}}"
    fonts = ("https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800"
             "&family=Inter:ital,wght@0,400;0,600;0,700;1,400;1,700"
             "&family=JetBrains+Mono:wght@400;600&display=swap")
    return ('<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            f'<link href="{fonts}" rel="stylesheet">\n'
            f"<style>\n{css_variables()}{FIGURE_CSS}</style>\n"
            f"<script>window.MathJax = {{tex: {{macros: {json.dumps(macros)}}}}};</script>\n")
