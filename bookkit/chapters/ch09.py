"""Chapter 9, attention that fits in fast memory: figures, animations, panels and numbers."""

from __future__ import annotations

import re
from html import escape

from bookkit import charts
from bookkit.svg import Fig

CH = "09-attention-kernels"
GB, MB = 2**30, 2**20


# small drawing helpers

def rich(f: Fig, x, y, text, cls="f-lbl small", anchor="start"):
    """Text in which {S} or {d} is drawn as the coloured dimension letter."""
    parts = re.split(r"\{(\w)\}", text)
    body = "".join(escape(p) if i % 2 == 0 else f'<tspan class="f-dim d{p}">{p}</tspan>'
                   for i, p in enumerate(parts))
    f.o.append(f'<text x="{x:g}" y="{y:g}" class="{cls}" text-anchor="{anchor}">{body}</text>')


def block(f: Fig, x, y, w, h, wdim=None, hdim=None, name="", cls="f-cell", below=True, left=True):
    """A tensor as one filled rectangle, drawn to scale, with coloured edges and letters."""
    f.rect(x, y, w, h, cls)
    for x1, y1, x2, y2, dim in ((x, y, x + w, y, wdim), (x, y + h, x + w, y + h, wdim),
                                (x, y, x, y + h, hdim), (x + w, y, x + w, y + h, hdim)):
        if dim:
            f.line(x1, y1, x2, y2, f"f-edge e{dim}")
        else:
            f.line(x1, y1, x2, y2, "f-axis")
    if wdim and below:
        f.text(x + w / 2, y + h + 17, wdim, f"f-dim d{wdim}", "middle")
    if hdim and left:
        f.text(x - 8, y + h / 2 + 5, hdim, f"f-dim d{hdim}", "end")
    if name:
        f.tag(x + w / 2, y - 25, name, "middle")


def outline(f: Fig, x, y, w, h):
    f.o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="none" '
               'stroke="var(--ink)" stroke-width="2.4"/>')


def num(v: float) -> str:
    """A measured number to three significant digits."""
    return f"{v:,.0f}" if v >= 1000 else f"{v:.3g}"


def ms(v: float) -> str:
    """A time in a table column: whole numbers from 100 up, one decimal from 10, two below."""
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}" if v >= 10 else f"{v:.2f}"


# figures

def score_table() -> Fig:
    """Everything plain attention touches for one head, to scale at S = 1024 and d = 128."""
    S, d = 1024, 128
    sp, dp, y = 160, 20, 64
    f = Fig(700, 300, "The tensors of plain attention drawn to scale")
    for x, name in ((40, "Q"), (95, "K"), (150, "V")):
        block(f, x, y, dp, sp, "d", "S", name, left=(name == "Q"))
    f.wire([(170, y + 28), (219, y + 28)])
    block(f, 220, y, sp, sp, "S", "S", "scores", cls="f-cell hot", left=False)
    f.wire([(380, y + 28), (429, y + 28)])
    block(f, 430, y, sp, sp, "S", "S", "weights", cls="f-cell hot", left=False)
    f.wire([(590, y + 28), (639, y + 28)])
    block(f, 640, y, dp, sp, "d", "S", "O", left=False)
    rich(f, 40, y + sp + 48, f"Each narrow tensor holds {{S}} * {{d}} = {S * d:,} numbers. "
         f"Each square holds {{S}} * {{S}} = {S * S:,}.")
    rich(f, 40, y + sp + 68, f"Drawn to scale for {{S}} = {S:,} and {{d}} = {d}, one head.",
         "f-lbl small mute")
    return f


def roundtrips() -> Fig:
    """What crosses between the two memories in plain attention, step by step."""
    f = Fig(700, 350, "Plain attention sends the score table across memory four times")
    f.rect(30, 56, 190, 250, "f-panel")
    f.rect(480, 56, 190, 250, "f-panel")
    f.text(125, 44, "fast memory: small", "f-lbl", "middle")
    f.text(575, 44, "slow memory: large", "f-lbl", "middle")
    f.text(575, 176, "Q, K, V, the scores,", "f-lbl small mute", "middle")
    f.text(575, 194, "the weights and the", "f-lbl small mute", "middle")
    f.text(575, 212, "output all live here", "f-lbl small mute", "middle")
    rows = [(104, "Q * K\u1d40", "read Q, K: 2 * {S} * {d}", False, "write scores: {S} * {S}", True),
            (184, "softmax", "read scores: {S} * {S}", True, "write weights: {S} * {S}", True),
            (264, "weights * V", "read weights, V: {S} * {S} + {S} * {d}", True,
             "write output: {S} * {d}", False)]
    for cy, op, read, read_hot, write, write_hot in rows:
        f.op(125, cy, op, 150)
        f.wire([(480, cy - 9), (221, cy - 9)])
        f.wire([(220, cy + 11), (479, cy + 11)])
        rich(f, 350, cy - 16, read, anchor="middle")
        rich(f, 350, cy + 28, write, anchor="middle")
        if read_hot:
            f.rect(236, cy - 30, 14, 14, "f-cell hot")
        if write_hot:
            f.rect(236, cy + 16, 14, 14, "f-cell hot")
    f.swatch(30, 334, "f-cell hot", "a whole table of scores crossing")
    return f


def online_frame(r: dict, k: int) -> Fig:
    """Frame k of the online softmax: 0 before anything, 1 to 3 after each block, 4 the result."""
    scores, B, steps = r["scores"], r["block"], r["steps"]
    f = Fig(640, 250, "Softmax of six scores, two at a time")
    f.text(40, 30, "scores, arriving two at a time", "f-lbl small mute")
    for i, s in enumerate(scores):
        b = i // B
        x = 40 + i * 70 + b * 24
        cls = "f-chip" if k == 0 or b > k - 1 else "f-chip hot" if b == k - 1 and k < 4 else "f-cell cached"
        f.rect(x, 42, 60, 44, cls)
        if cls == "f-cell cached":
            outline(f, x, 42, 60, 44)
        f.text(x + 30, 72, f"{s:g}", "f-lbl big", "middle")
        if k == 4:
            f.text(x + 30, 108, f"{r['online'][i]:.4f}", "f-mono", "middle")
    f.text(580, 108, "weights" if k == 4 else "", "f-lbl small mute")
    if k == 0:
        m, total, line = "-inf", "0", "nothing read yet"
    else:
        st = steps[min(k, 3) - 1]
        m, total = f"{st['m']:g}", f"{st['total']:.4f}"
        if k == 4:
            line = f"weight = exp(score - {m}) / {total}"
        else:
            prev = steps[k - 2] if k > 1 else None
            old = (f"{prev['total']:.4f} * exp({prev['m']:g} - {m}) + " if prev else "")
            line = "sum = " + old + " + ".join(f"exp({x:g} - {m})" for x in st["block"]) + f" = {total}"
    f.box(40, 130, 200, 58, f"m = {m}", "running maximum", big=True)
    f.box(270, 130, 200, 58, f"sum = {total}", "running sum", big=True)
    f.text(40, 226, line, "f-mono")
    return f


ONLINE_CAPTIONS = [
    "Before any score has been read, the maximum is minus infinity and the sum is zero.",
    "The first block sets the maximum to 3. The sum is taken relative to that maximum.",
    "A larger score arrives. The old sum is shrunk to the new maximum, then the block is added.",
    "The maximum does not move, so the old sum is kept as it is and the block is added.",
    "Every score has been seen once. One division turns each of them into its weight.",
]


def walk(r: int, c: int, write: bool | None = None) -> Fig:
    """The tile walk with query tile r meeting key tile c, and what fast memory holds."""
    G, tp, gx, gy = 4, 42, 110, 66
    f = Fig(480, 548, "Tiled attention: one tile of the score table at a time")
    f.text(gx + G * tp / 2, gy - 44, "columns: tiles of keys and values", "f-lbl small mute", "middle")
    f.text(gx + G * tp / 2, gy + G * tp + 38, "rows: tiles of queries", "f-lbl small mute", "middle")
    for i in range(G):
        for j in range(G):
            done = i < r or (i == r and j < c)
            cls = "f-cell mask" if j > i else "f-cell cached" if done else "f-cell"
            if (i, j) != (r, c):
                f.rect(gx + j * tp, gy + i * tp, tp, tp, cls)
    for x1, y1, x2, y2 in ((gx, gy, gx + G * tp, gy), (gx, gy + G * tp, gx + G * tp, gy + G * tp),
                           (gx, gy, gx, gy + G * tp), (gx + G * tp, gy, gx + G * tp, gy + G * tp)):
        f.line(x1, y1, x2, y2, "f-edge eS")
    f.text(gx - 36, gy + G * tp / 2 + 5, "S", "f-dim dS", "end")
    f.text(gx + G * tp / 2, gy + G * tp + 17, "S", "f-dim dS", "middle")
    with f.step(3):
        f.rect(gx + c * tp, gy + r * tp, tp, tp, "f-cell hot")
        f.badge(gx + c * tp + tp / 2, gy + r * tp + tp / 2, 3)
    with f.step(1):
        outline(f, gx, gy + r * tp, G * tp, tp)
        f.badge(gx - 18, gy + r * tp + tp / 2, 1)
    with f.step(2):
        f.badge(gx + c * tp + tp / 2, gy - 16, 2)
    lx = gx + G * tp + 34
    for n, (cls, label) in enumerate((("f-cell cached", "done"), ("f-cell hot", "in fast memory"),
                                      ("f-cell", "not yet"), ("f-cell mask", "future: skipped"))):
        f.swatch(lx, gy + 50 + n * 26, cls, label)

    py, by, dp = 314, 364, 30
    f.rect(20, py, 440, 160, "f-panel")
    f.text(28, py - 8, "fast memory: everything that is held at this moment", "f-lbl small")
    f.text(58, by + tp / 2 + 5, "T", "f-lbl small", "end")
    with f.step(1):
        block(f, 70, by, dp, tp, "d", None, "q")
        f.badge(85, by + tp + 44, 1)
    with f.step(2):
        block(f, 130, by, dp, tp, "d", None, "k")
        block(f, 190, by, dp, tp, "d", None, "v")
        f.badge(175, by + tp + 44, 2)
    with f.step(3):
        block(f, 250, by, tp, tp, None, None, "scores", cls="f-cell hot")
        f.text(271, by + tp + 17, "T", "f-lbl small", "middle")
        f.badge(271, by + tp + 44, 3)
    with f.step(4):
        block(f, 334, by, 9, tp, None, None, "")
        block(f, 352, by, 9, tp, None, None, "")
        f.tag(347, by - 25, "m, total", "middle")
        block(f, 398, by, dp, tp, "d", None, "acc")
        f.badge(379, by + tp + 44, 4)
    f.text(lx, gy + 172, f"query tile {r + 1}", "f-lbl small mute")
    f.text(lx, gy + 190, f"key tile {c + 1}", "f-lbl small mute")
    if c == r if write is None else write:  # the output leaves after the last key tile
        with f.step(5):
            f.wire([(428, by + tp / 2), (470, by + tp / 2), (470, 520), (300, 520)])
            f.text(60, 524, "acc / total: one tile of the output", "f-lbl small")
            f.badge(40, 520, 5)
    return f


def walk_frames() -> list:
    frames, n = [], 0
    for r in range(4):
        for c in range(r + 1):
            n += 1
            if c == 0 and r == 0:
                cap = ("The first query tile meets the first key tile. It is also the last one "
                       "this row needs, so its output is written.")
            elif c == 0:
                cap = (f"Query tile {r + 1} starts. Its maximum, sum and blend are reset, and it "
                       "meets key tile 1.")
            elif c == r:
                cap = (f"Key tile {c + 1} is the last that query tile {r + 1} may see. Divide, "
                       "write the output tile.")
            else:
                cap = (f"Key tile {c + 1} replaces key tile {c} in fast memory. The running "
                       "values absorb it.")
            frames.append((walk(r, c), cap))
    return frames


def pages(r: dict) -> Fig:
    """A sequence's pages scattered in the shared pool, read one at a time."""
    table, now = r["table"], 4
    f = Fig(700, 372, "Attention over a paged cache, one page at a time")
    f.text(30, 26, "block table: the pages of this sequence, in order", "f-lbl small mute")
    for n, page in enumerate(table):
        x = 30 + n * 40
        f.rect(x, 36, 34, 28, "f-chip hot" if n == now else "f-chip")
        f.text(x + 17, 55, page, "f-mono", "middle")
    cols, cw, ch, px, py = 16, 40, 28, 30, 116
    pool = len(table) and 64
    f.text(30, py - 12, f"the shared pool: {pool} pages of {r['page']} tokens each, numbered from 0",
           "f-lbl small mute")
    order = {page: n for n, page in enumerate(table)}
    for p in range(pool):
        x, y = px + (p % cols) * cw, py + (p // cols) * ch
        n = order.get(p)
        cls = "f-cell" if n is None else "f-cell hot" if n == now else "f-cell cached"
        f.rect(x, y, cw, ch, cls)
        if n is not None:
            f.text(x + cw / 2, y + 19, p, "f-mono", "middle")
    hot = table[now]
    hx, hy = px + (hot % cols) * cw + cw / 2, py + (hot // cols) * ch + ch
    by = py + 4 * ch + 46
    f.wire([(hx, hy), (hx, by - 13)])
    f.line(128, by - 12, 572, by - 12, "f-axis")
    for n in range(3):
        f.line(128 + n * 222, by - 12, 128 + n * 222, by, "f-axis")
    for n, (title, sub) in enumerate((("m", "running maximum"), ("total", "running sum"),
                                      ("acc", "running blend of values"))):
        f.box(30 + n * 222, by, 196, 52, title, sub, big=True)
    f.text(30, by + 76, "The three running values are all that is carried from one page to the next.",
           "f-lbl small mute")
    return f


def traffic_chart(r: dict) -> Fig:
    labels = ["plain"] + [f"{row['fast_kb']} KB" if row["fast_kb"] < 1024
                          else f"{row['fast_kb'] // 1024} MB" for row in r["rows"]]
    values = [r["plain_bytes"] / MB] + [row["tiled_bytes"] / MB for row in r["rows"]]
    return charts.bar_chart("Megabytes moved between slow and fast memory", labels, values,
                            "MB moved, one head", "plain attention, then tiled attention by size of fast memory")


def figures(result) -> dict:
    gpu = [row for row in result("spark", CH, "04_memory_and_time")["rows"] if "plain_ms" in row]
    xs = [f"{row['S']:,}" for row in gpu]
    return {
        "c09_score_table": score_table(),
        "c09_roundtrips": roundtrips(),
        "c09_walk_still": walk(2, 1, write=True),
        "c09_pages": pages(result("spark", CH, "05_paged_attention")),
        "c09_traffic": traffic_chart(result("spark", CH, "03_memory_traffic")),
        "c09_memory": charts.line_chart(
            "Extra memory of one attention layer as the sequence grows", xs,
            [("plain", [row["plain_bytes"] / GB for row in gpu], "a"),
             ("kernel", [row["kernel_bytes"] / GB for row in gpu], "b")],
            "GB beyond Q, K and V", "tokens in the sequence", unit="GB", fmt="{:.2f}"),
        "c09_time": charts.line_chart(
            "Time of one attention layer as the sequence grows", xs,
            [("plain", [row["plain_ms"] for row in gpu], "a"),
             ("kernel", [row["kernel_ms"] for row in gpu], "b")],
            "milliseconds", "tokens in the sequence", fmt="{:.1f}"),
    }


def animations(result) -> dict:
    r = result("spark", CH, "01_online_softmax")
    return {"c09_online": [(online_frame(r, k), ONLINE_CAPTIONS[k]) for k in range(5)],
            "c09_walk": walk_frames()}


PANELS = {
    "c09_tiled": ("c09_walk_still", "code/09-attention-kernels/tiled_attention.py", "tiled_attention",
                  {1: ["for i in range", "# One tile of queries", "# and three running values",
                       "# for each of its rows", "q = Q[", "T = q.shape", "# largest score so far",
                       "m = torch.full_like", "# sum of exp(score - m)", "total = torch.zeros",
                       "# blend of values", "acc = torch.zeros"],
                   2: ["# Tiles of keys", "# From i + T on", "# in the future", "for j in range",
                       "k = K[", "v = V["],
                   3: ["# (T, T): all", "# there are right now", "scores = q @", "ahead = pos",
                       "scores = scores.masked_fill"],
                   4: ["m_new = ", "# old sums", "shrink = ", "p = torch.exp", "total = total * shrink",
                       "acc = acc * shrink", "m = m_new"],
                   5: ["# divide once", "out[..., i:i + T"]}, "even"),
}

LISTINGS = {
    "c09_plain": ("code/09-attention-kernels/tiled_attention.py", "plain_attention"),
    "c09_online_loop": ("code/09-attention-kernels/01_online_softmax.py",
                        ("m = float(", "steps.append")),
    "c09_tiled_traffic": ("code/09-attention-kernels/tiled_attention.py", "tiled_traffic"),
    "c09_measure": ("code/09-attention-kernels/04_memory_and_time.py",
                    ("def measure(fn", "return best, extra")),
    "c09_paged": ("code/09-attention-kernels/05_paged_attention.py",
                  ("def attend_paged", "return acc / total")),
}

OUTPUTS = {
    "c09_online": ("spark", CH, "01_online_softmax"),
    "c09_equal": ("spark", CH, "02_tiled_equals_plain"),
    "c09_traffic": ("spark", CH, "03_memory_traffic"),
    "c09_gpu": ("spark", CH, "04_memory_and_time"),
    "c09_paged": ("spark", CH, "05_paged_attention"),
}


def variables(result) -> dict:
    v: dict = {}
    os_ = result("spark", CH, "01_online_softmax")
    v["os"] = {"m1": f"{os_['steps'][0]['m']:g}", "m2": f"{os_['steps'][1]['m']:g}",
               "sum1": f"{os_['steps'][0]['total']:.4f}", "sum2": f"{os_['steps'][1]['total']:.4f}",
               "sum3": f"{os_['steps'][2]['total']:.4f}",
               "shrink2": f"{os_['steps'][1]['shrink']:.4f}"}
    eq = result("spark", CH, "02_tiled_equals_plain")
    v["eq"] = {"S": eq["S"], "d": eq["d"], "scores_plain": f"{eq['scores_plain']:,}",
               "worst_gap": f"{max(row['gap'] for row in eq['rows']):.0e}",
               "gap32": f"{eq['gap32']:.0e}",
               **{f"t{row['tile']}": f"{row['scores_alive']:,}" for row in eq["rows"]}}
    tr = result("spark", CH, "03_memory_traffic")
    v["tr"] = {"S": f"{tr['S']:,}", "d": tr["d"], "plain_mb": f"{tr['plain_bytes'] / MB:,.0f}",
               "break_even": tr["d"] // 2,
               **{f"f{row['fast_kb']}": {"tile": row["tile"], "mb": f"{row['tiled_bytes'] / MB:,.0f}",
                                          "ratio": num(row["ratio"]),
                                          "inverse": num(1 / row["ratio"])} for row in tr["rows"]}}
    for m in ("spark", "a100"):
        gpu = result(m, CH, "04_memory_and_time")
        rows = {}
        for row in gpu["rows"]:
            e = {"table_gb": num(row["table_bytes"] / GB),
                 "inputs_mb": num(row["inputs_bytes"] / MB),
                 "kernel_mb": num(row["kernel_bytes"] / MB), "kernel_ms": ms(row["kernel_ms"]),
                 "tiled_mb": num(row["tiled_bytes"] / MB), "tiled_ms": ms(row["tiled_ms"]),
                 "tiled_slower": num(row["tiled_ms"] / row["kernel_ms"])}
            if "plain_ms" in row:
                e |= {"plain_gb": num(row["plain_bytes"] / GB), "plain_ms": ms(row["plain_ms"]),
                      "plain_tables": f"{row['plain_bytes'] / row['table_bytes']:.1f}",
                      "speedup": num(row["plain_ms"] / row["kernel_ms"]),
                      "memory_ratio": f"{row['plain_bytes'] / row['kernel_bytes']:,.0f}",
                      "tiled_vs_plain": num(row["plain_ms"] / row["tiled_ms"])}
            else:
                e["plain_would_gb"] = f"{2 * row['table_bytes'] / GB:.0f}"
            rows[f"s{row['S']}"] = e
        by_s = {row["S"]: row for row in gpu["rows"]}
        v[m] = {"H": gpu["H"], "d": gpu["d"], "tile": f"{gpu['tile']:,}",
                "kernel_growth": f"{by_s[32768]['kernel_ms'] / by_s[16384]['kernel_ms']:.1f}",
                **rows}
    pg = result("spark", CH, "05_paged_attention")
    v["pg"] = {"S": pg["S"], "page": pg["page"], "pages": pg["pages"],
               "copied_kb": f"{pg['copied_bytes'] / 1024:.0f}", "gap": f"{pg['gap']:.0e}"}
    return {"c09": v}
