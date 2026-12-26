"""Figures, animation, code panel, outputs and numbers for the chapter on prefix reuse."""

from __future__ import annotations

from bookkit import charts
from bookkit.svg import ROW, Fig

CH = "10-prefix-reuse"
CELL, TALL = 22, 24  # one token of a small example
FCFS, PREFIX = "first come, first served", "longest cached prefix first"


def _outline(f: Fig, x, y, w, h, dash=False):
    extra = ' stroke-dasharray="4 3"' if dash else ""
    f.o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="none" '
               f'stroke="var(--{"mute" if dash else "ink"})" stroke-width="1.2"{extra}/>')


def _tokens(f: Fig, x, y, tokens, cls="f-cell", ghost=False):
    """A run of tokens as numbered cells, one cell per token."""
    for i, t in enumerate(tokens):
        if not ghost:
            f.rect(x + i * CELL, y, CELL, TALL, cls)
        f.text(x + i * CELL + CELL / 2, y + 16, t, "f-tick" if ghost else "f-tick strong", "middle")
    _outline(f, x, y, len(tokens) * CELL, TALL, dash=ghost)


def _key(f: Fig, series, x, y):
    """A chart key in an empty corner: one line per series."""
    for i, (name, _values, cls) in enumerate(series):
        f.o.append(f'<circle cx="{x:g}" cy="{y + i * 20 - 4:g}" r="4" class="f-dot {cls}"/>')
        f.text(x + 12, y + i * 20, name, "f-tick strong")


# The small tree of the first script.

def _layout(nodes, x, gap, rows, pitch):
    """Give every node an (x, y): x by the tokens before it, y by the leaves below it."""
    ys = []
    for node in nodes:
        node["x"] = x
        kids = node["children"]
        below = _layout(kids, x + len(node["tokens"]) * CELL + gap, gap, rows, pitch)
        node["y"] = sum(below) / len(below) if kids else next(rows) * pitch
        ys.append(node["y"])
    return ys


def _same(a, b):
    return next((n for n in b if n["tokens"][0] == a["tokens"][0]), None)


def _draw_tree(f: Fig, nodes, kept, parent, ox, oy):
    """Draw `nodes`. A node that is missing from `kept` was evicted and is drawn as a ghost."""
    for node in nodes:
        x, y = ox + node["x"], oy + node["y"]
        alive = _same(node, kept) if kept is not None else None
        gone = kept is not None and alive is None
        if not gone:
            f.wire([parent, (x - 1, y + TALL / 2)])
        _tokens(f, x, y, node["tokens"], "f-cell cached" if node["refs"] else "f-cell", ghost=gone)
        if gone:
            f.text(x, y + TALL + 14, "evicted", "f-tick")
        else:
            f.text(x, y + TALL + 14, f"readers {node['refs']}", "f-tick")
            f.text(x, y + TALL + 28, f"used at {node['used']}", "f-tick")
        _draw_tree(f, node["children"], alive["children"] if alive else ([] if gone else None),
                   (x + len(node["tokens"]) * CELL, y + TALL / 2), ox, oy)


def tree(r: dict) -> Fig:
    """The tree before and after it had to shrink while one request was reading a path."""
    f = Fig(720, 330, "A radix tree shrinking while a request reads one of its paths")
    gap, pitch = 34, 80
    for ox, title, kept in ((36, "Three sequences stored, one being read", None),
                            (400, f"After shrinking to {r['tokens_after']} tokens", r["after"])):
        nodes = r["before"]
        ys = _layout(nodes, 0, gap, iter(range(20)), pitch)
        oy = 62
        root = (ox - 14, oy + sum(ys) / len(ys) + TALL / 2)
        f.text(ox - 24, 30, title, "f-lbl head")
        f.o.append(f'<circle cx="{root[0] - 6:g}" cy="{root[1]:g}" r="6" class="f-badge"/>')
        _draw_tree(f, nodes, kept, root, ox, oy)
    f.swatch(12, 314, "f-cell cached", "the path a request is reading: its count of readers is 1, so it cannot be evicted")
    return f


def lookup(r: dict) -> Fig:
    """One prompt looked up two ways: whole blocks by hash, and to the token by the tree."""
    prompt, block = r["prompt"], r["block"]
    f = Fig(720, 212, "The same prompt found by block hashes and by the radix tree")
    x0, cell, tall = 250, 36, 30
    for y, name, found, sub in ((40, "block hashes", r["by_hash"], f"whole blocks of {block}"),
                                (116, "radix tree", r["by_tree"], "to the token")):
        f.text(20, y + 14, name, "f-lbl head")
        f.text(20, y + 32, f"finds {found} tokens: {sub}", "f-lbl small mute")
        for i, t in enumerate(prompt):
            f.rect(x0 + i * cell, y, cell, tall, "f-cell cached" if i < found else "f-cell")
            f.text(x0 + i * cell + cell / 2, y + 20, t, "f-tick strong", "middle")
        _outline(f, x0, y, len(prompt) * cell, tall)
        if name == "block hashes":
            for b in range(0, len(prompt) + 1, block):
                f.line(x0 + b * cell, y - 7, x0 + b * cell, y + tall + 7, "f-axis")
    f.text(x0 + len(prompt) * cell / 2, 166, "S", "f-dim dS", "middle")
    f.swatch(x0, 194, "f-cell cached", "found in the cache")
    f.swatch(x0 + 170, 194, "f-cell", "to compute")
    return f


def _path_sizes(nodes, prompt):
    """Tokens matched in each node along the way of `prompt` through a printed tree."""
    sizes, hit = [], 0
    while True:
        node = next((n for n in nodes if hit < len(prompt) and n["tokens"][0] == prompt[hit]), None)
        if node is None:
            return sizes
        n = 0
        while n < len(node["tokens"]) and hit < len(prompt) and node["tokens"][n] == prompt[hit]:
            n, hit = n + 1, hit + 1
        sizes.append(n)
        if n < len(node["tokens"]):
            return sizes
        nodes = node["children"]


def _hot_rows(f: Fig, x, y, first, count, w=96):
    for r in range(first, first + count):
        f.rect(x, y + r * ROW, w, ROW, "f-cell hot")
    for c in range(1, 8):
        f.line(x + c * w / 8, y + first * ROW, x + c * w / 8, y + (first + count) * ROW, "f-gridline")


def serve_flow(r: dict) -> Fig:
    """One request from lookup to insert, with the rows of K drawn one per token."""
    prompt = r["prompt"]
    sizes = _path_sizes(r["before"], prompt)
    hit, total = sum(sizes), len(prompt)
    new = total - hit
    f = Fig(470, 690, "Serving one request from the tree")
    px = 115  # the prompt strip

    with f.step(1):
        f.tag(px, 10, "prompt")
        for i, t in enumerate(prompt):
            f.rect(px + i * CELL, 34, CELL, TALL, "f-cell cached" if i < hit else "f-cell hot")
            f.text(px + i * CELL + CELL / 2, 50, t, "f-tick strong", "middle")
        _outline(f, px, 34, total * CELL, TALL)
        f.text(px + hit * CELL / 2, 76, f"{hit} found in the tree", "f-lbl small", "middle")
        f.text(px + hit * CELL + new * CELL / 2, 76, f"{new} new", "f-lbl small", "middle")
        f.badge(84, 46, 1)

    ny = 152  # the nodes of the path, each with the rows it owns
    xs = [40 + i * 140 for i in range(len(sizes))]
    start = 0
    with f.step(2):
        for x, n in zip(xs, sizes, strict=True):
            run = " ".join(str(t) for t in prompt[start:start + n])
            f.tensor(x, ny, "d", "S", f"K of {run}", rows=n, cached=n, stack=True, wl_dx=-30)
            start += n
        f.text(40, ny - 38, "the nodes on the path, pinned while the request runs", "f-lbl small mute")
        f.badge(22, ny - 42, 2)

    jy = ny + max(sizes) * ROW + 62
    ky = jy + 54
    kx = 70
    with f.step(3):
        for x, n in zip(xs, sizes, strict=True):
            f.wire([(x + 48, ny + n * ROW + 22), (x + 48, jy - 30), (kx + 48, jy - 30), (kx + 48, jy - 17)],
                   arrow=x == xs[0])
        f.op(kx + 48, jy, "join the rows", 150)
        f.wire([(kx + 48, jy + 17), (kx + 48, ky - 12)])
        f.tensor(kx, ky, "d", "S", "past", rows=hit, cached=hit, stack=True, name_pos="left", wl_dx=-30)
        f.badge(kx + 142, jy, 3)

    mx, my = 316, ky + hit * ROW / 2
    oy = ky + hit * ROW + 78
    with f.step(4):
        f.wire([(px + hit * CELL + new * CELL / 2, 82), (px + hit * CELL + new * CELL / 2, 92),
                (440, 92), (440, my), (mx + 76, my)])
        f.wire([(kx + 112, my), (mx - 76, my)])
        f.op(mx, my, "model(rest, past)", 150)
        f.wire([(mx, my + 17), (mx, oy - 34), (kx + 48, oy - 34), (kx + 48, oy - 12)])
        f.tensor(kx, oy, "d", "S", "K after", rows=total, cached=hit, stack=True, name_pos="left",
                 wl_dx=-30)
        _hot_rows(f, kx, oy, hit, new)
        f.badge(mx, my - 34, 4)

    ly = oy + hit * ROW
    with f.step(5):
        f.text(mx + 10, oy + 4, "old leaves go if room is needed", "f-lbl small mute", "middle")
        f.op(mx, oy + 32, "evict(room)", 130)
        f.badge(mx - 86, oy + 32, 5)
    with f.step(6):
        f.wire([(kx + 106, ly + new * ROW / 2), (mx - 74, ly + new * ROW / 2)])
        f.tensor(mx - 48, ly, "d", "S", "new leaf", rows=new, stack=True, name_pos="right")
        _hot_rows(f, mx - 48, ly, 0, new)
        f.badge(mx - 48 + 60, ly + new * ROW + 34, 6)

    f.swatch(20, ly + new * ROW + 64, "f-cell cached", "read from the tree")
    f.swatch(200, ly + new * ROW + 64, "f-cell hot", "computed for this request")
    f.h = ly + new * ROW + 82
    return f


# Charts.

def hit_chart(r: dict) -> Fig:
    rows = r["rows"]
    f = charts.line_chart("Time to the first token by how much of the prompt was cached",
                          [f"{row['cached']:,}" for row in rows],
                          [("first token", [row["ttft_ms"] for row in rows], "b")],
                          "ms to the first token",
                          f"tokens already cached, of a prompt of {r['prompt_tokens']:,}",
                          end_labels=False)
    f.text(566, 66, f"nothing cached: {rows[0]['ttft_ms']:.0f} ms", "f-tick strong", "end")
    f.text(566, 86, f"everything cached: {rows[-1]['ttft_ms']:.0f} ms", "f-tick strong", "end")
    return f


def budget_chart(rows: list[dict], label: str, key_xy) -> Fig:
    by = {o: [100 * r["hit_rate"] for r in rows if r["order"] == o]
          for o in ("arrival order", "longest prefix")}
    budgets = [f"{r['budget']:,}" for r in rows if r["order"] == "arrival order"]
    series = [("first come, first served", by["arrival order"], "a"),
              ("longest cached prefix first", by["longest prefix"], "b")]
    f = charts.line_chart(label, budgets, series, "% of prompt tokens found in the cache",
                          "token rows the cache may keep", end_labels=False)
    _key(f, series, *key_xy)
    return f


def layouts(r: dict) -> Fig:
    """The first prompts of the retrieval run in two layouts, drawn to scale."""
    scale, x0, rh = 0.36, 20, 22
    shown = [lay for lay in r["layouts"] if lay["name"] in ("as retrieved", "one fixed order")]
    n = len(shown[0]["first"])
    titles = {"as retrieved": "Documents in the order they were retrieved",
              "one fixed order": "The same documents in one fixed order"}
    f = Fig(720, 86 + 2 * (n * (rh + 6) + 44), "Retrieval prompts in two layouts")
    y = 30
    f.text(x0 + shown[0]["first"][0]["tokens"] * scale + 4, y + 2, "S", "f-dim dS", "end")
    doc = r["doc_tokens"]
    for lay in shown:
        f.text(x0, y, titles[lay["name"]], "f-lbl head")
        y += 14
        for row in lay["first"]:
            total = row["tokens"]
            system = r["system_tokens"]
            edges = [0, system] + [system + (i + 1) * doc for i in range(len(row["docs"]))] + [total]
            f.rect(x0, y, total * scale, rh, "f-cell")
            f.rect(x0, y, row["hit"] * scale, rh, "f-cell cached")
            names = ["system"] + [f"doc {d}" for d in row["docs"]] + [""]
            for a, b, name in zip(edges[:-1], edges[1:], names, strict=True):
                _outline(f, x0 + a * scale, y, (b - a) * scale, rh)
                f.text(x0 + (a + b) / 2 * scale, y + 15, name, "f-tick strong", "middle")
            f.text(x0 + total * scale + 12, y + 15, f"found {row['hit']:,} of {total:,}", "f-tick")
            y += rh + 6
        y += 30
    f.swatch(x0, y, "f-cell cached", "found in the cache")
    f.swatch(x0 + 170, y, "f-cell", "to compute")
    f.text(x0 + 300, y + 1, "the last box of every row is the question", "f-lbl small mute")
    f.h = y + 16
    return f


def splice_chart(gap: list[float]) -> Fig:
    """One bar per layer: how far a document's values behind X are from its values behind Y."""
    values = [100 * g for g in gap]
    top = charts.nice_max(max(values))
    f, (x0, x1, y0, y1) = charts._frame("How far a document's cached values are from the right "
                                        "ones, layer by layer", "% relative difference of V",
                                        "layer", top)
    slot = (x1 - x0) / len(values)
    peak = values.index(max(values))
    for i, v in enumerate(values):
        h = (y0 - y1) * v / top
        bx = x0 + i * slot + slot * 0.18
        f.rect(bx, y0 - h, slot * 0.64, h, "f-bar")
        if i % 4 == 0 or i == len(values) - 1:
            f.text(bx + slot * 0.32, y0 + 18, i, "f-tick", "middle")
        if i == 0:  # a bare 0: anything wider would run into the next bar
            f.text(bx + slot * 0.32, y0 - h - 7, f"{v:.0f}", "f-tick strong", "middle")
        elif i == 1:  # ends at the bar's right edge, clear of the taller bar beside it
            f.text(bx + slot * 0.64, y0 - h - 7, f"{v:.1f}", "f-tick strong", "end")
        elif i in (peak, len(values) - 1):
            f.text(bx + slot * 0.32, y0 - h - 7, f"{v:.0f}", "f-tick strong", "middle")
    return f


# The animation: six requests, a cache with room for one prefix, two orders of service.

def order_frame(r: dict, k: int) -> Fig:
    f = Fig(720, 350, f"Two orders of service after {k} requests")
    names = r["requests"]
    f.text(700, 24, f"{k} of {len(names)} served", "f-lbl head", "end")
    for y, order in ((54, FCFS), (208, PREFIX)):
        steps = r["orders"][order]["steps"]
        done = steps[:k]
        f.text(20, y - 14, order[0].upper() + order[1:], "f-lbl head")
        f.text(20, y + 20, "waiting", "f-lbl small mute")
        f.text(20, y + 68, "served", "f-lbl small mute")
        served = {s["name"] for s in done}
        for i, name in enumerate(names):
            x = 96 + i * 62
            f.rect(x, y, 50, 28, "f-chip ghost" if name in served else "f-chip")
            f.text(x + 25, y + 19, name, "f-lbl small mute" if name in served else "f-lbl", "middle")
            f.rect(x, y + 48, 50, 28, "f-chip ghost")
        for i, s in enumerate(done):
            x = 96 + i * 62
            f.rect(x, y + 48, 50, 28, "f-chip hot" if s["hit"] else "f-chip")
            f.text(x + 25, y + 67, s["name"], "f-lbl", "middle")
            f.text(x + 25, y + 92, f"{s['hit']} of {s['tokens']}", "f-tick", "middle")
        f.rect(500, y, 200, 76, "f-panel")
        held = " and ".join(done[-1]["held"]) if done else ""
        f.text(600, y + 24, "the cache holds", "f-lbl small mute", "middle")
        f.text(600, y + 48, f"prefix {held}" if held else "nothing", "f-lbl head", "middle")
        used = done[-1]["tree_tokens"] if done else 0
        f.text(600, y + 68, f"{used} of {r['budget']} tokens", "f-tick", "middle")
        found = sum(s["hit"] for s in done)
        f.text(96, y + 110, f"prompt tokens found in the cache so far: {found}", "f-lbl small")
    f.rect(430, 324, 14, 14, "f-chip hot")
    f.text(452, 336, "served with its prefix found in the cache", "f-lbl small")
    return f


def order_caption(r: dict, k: int) -> str:
    if k == 0:
        return (f"Six requests wait. A1, A2 and A3 begin with the same {r['prefix']} tokens, and so "
                f"do B1, B2 and B3. The cache has room for {r['budget']} tokens.")
    a, b = r["orders"][FCFS]["steps"][k - 1], r["orders"][PREFIX]["steps"][k - 1]
    def what(s):
        return f"{s['name']} and finds {s['hit']} tokens" if s["hit"] else f"{s['name']} and finds nothing"
    return f"In order of arrival the server takes {what(a)}. Longest prefix first takes {what(b)}."


def figures(result) -> dict:
    t = result("spark", CH, "01_radix_tree")
    hit = result("spark", CH, "02_hit_length")
    replay = result("spark", CH, "04_replay")
    ret = result("spark", CH, "05_retrieval")
    return {
        "c10_tree": tree(t),
        "c10_lookup": lookup(t),
        "c10_serve_flow": serve_flow(t),
        "c10_hit_length": hit_chart(hit),
        "c10_chat": budget_chart(replay["chat"], "Chat: prompt tokens found in the cache, by order "
                                 "of service and cache budget", (330, 232)),
        "c10_few_shot": budget_chart(replay["few_shot"], "Few-shot: prompt tokens found in the "
                                     "cache, by order of service and cache budget", (330, 232)),
        "c10_layouts": layouts(ret),
        "c10_retrieval": charts.bar_chart(
            "Prompt tokens found in the cache, by how the documents are laid out",
            [lay["name"] for lay in ret["layouts"]], [100 * lay["hit_rate"] for lay in ret["layouts"]],
            "% of prompt tokens found in the cache", "order of the documents in the prompt"),
        "c10_splice": splice_chart(ret["splice"]["gap"]),
    }


def animations(result) -> dict:
    r = result("spark", CH, "03_order_tiny")
    return {"c10_order": [(order_frame(r, k), order_caption(r, k))
                          for k in range(len(r["requests"]) + 1)]}


PANELS = {
    "c10_serve": ("c10_serve_flow", "code/10-prefix-reuse/serve.py",
                  ("# The longest cached prefix", "tree.evict()"),
                  {1: ["# The longest cached", "tree.match", "# The last token",
                       "# is the first token", "reuse = min"],
                   2: ["# may evict", "tree.pin"],
                   3: ["past = None", "if reuse:", "tree.gather", "DynamicCache(joined)"],
                   4: ["# Prefill only", "out = run(model, prompt", "first = out"],
                   5: ["# Least recently", "tree.evict(room"],
                   6: ["full = [", "for layer in out.cache", "new = (", "kept = rows",
                       "tree.insert", "tree.unpin"]}, "stack"),
}

LISTINGS = {
    "c10_node": ("code/10-prefix-reuse/radix_cache.py", "Node"),
    "c10_walk": ("code/10-prefix-reuse/radix_cache.py", "RadixCache.walk"),
    "c10_match": ("code/10-prefix-reuse/radix_cache.py", "RadixCache.match"),
    "c10_split": ("code/10-prefix-reuse/radix_cache.py", "RadixCache.split"),
    "c10_gather": ("code/10-prefix-reuse/radix_cache.py", "RadixCache.gather"),
    "c10_evict": ("code/10-prefix-reuse/radix_cache.py", "RadixCache.evict"),
    "c10_pick": ("code/10-prefix-reuse/03_order_tiny.py", "pick"),
    "c10_pick_patient": ("code/10-prefix-reuse/04_replay.py", "pick"),
    "c10_replay": ("code/10-prefix-reuse/04_replay.py", "replay"),
    "c10_splice": ("code/10-prefix-reuse/05_retrieval.py", ("cut = len(system)", "changed = (")),
}

OUTPUTS = {
    "c10_tree": ("spark", CH, "01_radix_tree"),
    "c10_hit_length": ("spark", CH, "02_hit_length"),
    "c10_order_tiny": ("spark", CH, "03_order_tiny"),
    "c10_replay": ("spark", CH, "04_replay"),
    "c10_retrieval": ("spark", CH, "05_retrieval", ("as retrieved", "most popular first")),
    "c10_splice": ("spark", CH, "05_retrieval", ("document D cached", "first choice changes")),
}


def _ms(v: float) -> str:
    return f"{v:.0f}" if v >= 100 else f"{v:.1f}"


def _row(rows, order, budget):
    return next(r for r in rows if r["order"] == order and r["budget"] == budget)


def _replay_vars(replay: dict) -> dict:
    out = {}
    for name in ("chat", "few_shot"):
        rows = replay[name]
        v = {"requests": rows[0]["requests"], "prompt_tokens": f"{rows[0]['prompt_tokens']:,}"}
        for r in rows:
            key = {"arrival order": "fcfs", "longest prefix": "prefix",
                   "longest prefix, patient": "patient"}[r["order"]]
            v.setdefault(f"b{r['budget']}", {})[key] = {
                "hit": f"{100 * r['hit_rate']:.0f}", "ttft": _ms(r["ttft_ms"]),
                "wait": r["longest_wait"], "found": f"{r['found']:,}"}
        out[name] = v
    return out


def variables(result) -> dict:
    t = result("spark", CH, "01_radix_tree")
    tiny = result("spark", CH, "03_order_tiny")
    v: dict = {"tree": {"stored": sum(len(n["tokens"]) for n in _flat(t["before"])),
                        "text": t["text_tokens"], "by_hash": t["by_hash"], "by_tree": t["by_tree"],
                        "block": t["block"], "after": t["tokens_after"]},
               "tiny": {"budget": tiny["budget"], "prefix": tiny["prefix"],
                        "fcfs_found": tiny["orders"][FCFS]["found"],
                        "prefix_found": tiny["orders"][PREFIX]["found"],
                        "total": tiny["orders"][FCFS]["total"]}}
    for m in ("spark", "a100"):
        hit = result(m, CH, "02_hit_length")
        ret = result(m, CH, "05_retrieval")
        rows = {r["cached"]: r for r in hit["rows"]}
        none, full = hit["rows"][0], hit["rows"][-1]
        v[m] = {
            "hit": {"prompt": f"{hit['prompt_tokens']:,}", "find_ms": _ms(hit["find_ms"]),
                    "kb": f"{hit['bytes_per_token'] / 1024:.0f}",
                    "prompt_mb": f"{hit['bytes_per_token'] * hit['prompt_tokens'] / 2**20:.0f}",
                    "none": _ms(none["ttft_ms"]), "full": _ms(full["ttft_ms"]),
                    "gain": f"{none['ttft_ms'] / full['ttft_ms']:.0f}",
                    "layers": hit["layers"],
                    "kernel_rows": f"{hit['kernel']['rows']:,}",
                    "kernel_whole": f"{hit['kernel']['whole_ms']:.1f}",
                    "kernel_rest": f"{hit['kernel']['rest_ms']:.1f}",
                    "kernel_ratio": f"{hit['kernel']['rest_ms'] / hit['kernel']['whole_ms']:.1f}",
                    "kernel_extra": f"{hit['layers'] * (hit['kernel']['rest_ms'] - 0.75 * hit['kernel']['whole_ms']):.0f}",
                    **{f"c{c}": {"ms": _ms(r["ttft_ms"]), "computed": f"{r['computed']:,}",
                                 "share": f"{100 * r['ttft_ms'] / none['ttft_ms']:.0f}"}
                       for c, r in rows.items()}},
            **_replay_vars(result(m, CH, "04_replay")),
            "ret": {lay["name"].replace(" ", "_"): {"hit": f"{100 * lay['hit_rate']:.0f}",
                                                    "ttft": _ms(lay["ttft_ms"])}
                    for lay in ret["layouts"]},
        }
    ret = result("spark", CH, "05_retrieval")
    gap = ret["splice"]["gap"]
    v["ret"] = {"requests": ret["requests"], "doc": ret["doc_tokens"],
                "changed": ret["splice"]["changed"], "positions": ret["splice"]["positions"],
                "gap_first": f"{100 * gap[0]:.1f}", "gap_second": f"{100 * gap[1]:.1f}",
                "gap_max": f"{100 * max(gap):.0f}", "gap_max_layer": gap.index(max(gap)),
                "layers": len(gap)}
    replay = result("spark", CH, "04_replay")
    per_row = result("spark", CH, "02_hit_length")["bytes_per_token"]
    v["patience"] = replay["patience"]
    v["budget"] = {f"b{b}": {"rows": f"{b:,}", "mb": f"{b * per_row / 2**20:,.0f}"}
                   for b in sorted({r["budget"] for r in replay["chat"]})}
    return {"c10": v}


def _flat(nodes):
    for node in nodes:
        yield node
        yield from _flat(node["children"])
