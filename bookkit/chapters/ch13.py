"""Figures, animation, code panel, outputs and numbers for the chapter on a cache that does not fit."""

from __future__ import annotations

from bookkit import charts
from bookkit.figures import flow
from bookkit.svg import Fig

CH = "13-cache-does-not-fit"
DIR = "code/13-cache-does-not-fit"
CELL, GAP, TALL = 24, 12, 30  # one token row, the space between blocks, the height of a strip


def _outline(f: Fig, x, y, w, h, dash=False):
    extra = ' stroke-dasharray="5 4"' if dash else ""
    f.o.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="none" '
               f'stroke="var(--ink)" stroke-width="1.2"{extra}/>')


def _block(f: Fig, x, y, size, name="", rows=0, hot=False, cell=CELL, tall=TALL, free="f-cell mask"):
    """One block: `rows` of its rows hold tokens of sequence `name`, the rest are empty."""
    for r in range(size):
        used = r < rows
        cls = ("f-cell hot" if hot else "f-cell cached") if used else ("f-cell" if name else free)
        f.rect(x + r * cell, y, cell, tall, cls)
        if used and cell >= 16:
            f.text(x + r * cell + cell / 2, y + tall / 2 + 5, name, "f-tick strong", "middle")
    _outline(f, x, y, size * cell, tall)


# The animation: the three-request example under the swap policy, one frame per decode pass.

def _pool_frame(r: dict, i: int) -> Fig:
    size, blocks, hist = r["block_size"], r["pool_blocks"], r["swap"]["history"]
    snap, prev = hist[i], hist[i - 1] if i else {"running": [], "waiting": []}
    f = Fig(720, 300, "The block pool and host memory after one decode pass")
    x0, y0 = 30, 62
    step = size * CELL + GAP
    was = {s["name"]: s["blocks"] for s in prev["running"]}
    away = {w["name"] for w in prev["waiting"] if w["on_host"]}
    f.tag(x0, 14, "GPU memory: the block pool")
    owner = {}
    for s in snap["running"]:
        for j, b in enumerate(s["blocks"]):
            owner[b] = (s["name"], min(size, s["rows"] - j * size), s["name"] in away)
    for b in range(blocks):
        name, rows, back = owner.get(b, ("", 0, False))
        _block(f, x0 + b * step, y0, size, name, rows, hot=back)
        f.text(x0 + b * step + size * CELL / 2, y0 + TALL + 16, f"block {b}", "f-tick", "middle")
    free = blocks - len(owner)
    f.text(x0 + blocks * step - GAP, 28, f"pass {snap['step']}: {free} of {blocks} blocks free",
           "f-lbl", "end")

    hy = 176
    f.tag(x0, hy - 34, "host memory")
    f.rect(x0, hy - 10, 3 * step + 8, TALL + 44, "f-panel")
    parked = [w for w in snap["waiting"] if w["on_host"]]
    if not parked:
        f.text(x0 + 14, hy + 30, "nothing parked here", "f-lbl small mute")
    for w in parked:
        new = w["name"] in was
        n = -(-w["rows"] // size)
        for j in range(n):
            _block(f, x0 + 12 + j * step, hy, size, w["name"], min(size, w["rows"] - j * size), hot=new)
        f.text(x0 + 12, hy + TALL + 18, f"{w['name']}: {w['rows']} token rows, copied here"
               if new else f"{w['name']}: {w['rows']} token rows, waiting", "f-lbl small")
        if new:
            mid = x0 + was[w["name"]][0] * step + size * CELL / 2
            into = x0 + 3 * step - 30  # a point above the host panel, clear of both tags
            f.wire([(mid, y0 + TALL + 22), (mid, y0 + TALL + 34), (into, y0 + TALL + 34),
                    (into, hy - 12)])

    lx = x0 + 3 * step + 40
    f.tag(lx, hy - 34, "waiting line")
    names = [w["name"] for w in snap["waiting"]]
    f.text(lx, hy + 12, ("first in line: " + ", ".join(names)) if names else "empty", "f-lbl")
    f.text(lx, hy + 36, "running: " + (", ".join(s["name"] for s in snap["running"]) or "nobody"),
           "f-lbl")
    f.swatch(x0, 282, "f-cell cached", "a stored token row")
    f.swatch(x0 + 170, 282, "f-cell hot", "rows copied in this pass")
    f.swatch(x0 + 380, 282, "f-cell", "room left in a block")
    f.swatch(x0 + 550, 282, "f-cell mask", "a free block")
    return f


def _caption(r: dict, i: int) -> str:
    hist = r["swap"]["history"]
    snap = hist[i]
    before = {w["name"] for w in (hist[i - 1]["waiting"] if i else []) if w["on_host"]}
    letters = [q["name"] for q in r["requests"]]
    new, back, out, done = [], [], [], []
    for kind, rid in snap["events"]:
        name = letters[rid]
        if kind == "in":
            (back if name in before else new).append(name)
        else:
            (out if kind == "out" else done).append(name)
    said = []
    if new:
        said.append(f"{', '.join(new)} admitted: the prompts fit")
    if out:
        said.append(f"the pool is dry, so {out[0]}, the newest, is copied to host memory "
                    "and its blocks go to the others")
    if back:
        blocks = next(s["blocks"] for s in snap["running"] if s["name"] == back[0])
        said.append(f"{back[0]} is copied back, into blocks {' and '.join(map(str, blocks))}")
    if done:
        said.append(f"{' and '.join(done)} finished and handed back {'their' if len(done) > 1 else 'its'} blocks")
    if not said:
        free = r["pool_blocks"] - sum(len(s["blocks"]) for s in snap["running"])
        said.append("every running sequence stored one more row" + (
            "; no block is free now" if free == 0 else ""))
    return f"Pass {snap['step']}: " + "; ".join(said) + "."


def choices() -> Fig:
    """The three things a server can do when the pool is dry, side by side."""
    f = Fig(720, 268, "Three ways to cope with a block pool that has run dry")
    cell, size, n = 8, 4, 6
    cols = [
        ("Reserve", "never over-commit", [4, 3, 0, 0, 4, 1], None,
         "newcomers wait at the door", "price: idle memory", "and a long queue"),
        ("Recompute", "forget, and redo later", [4, 4, 4, 4, 4, 2], 4,
         "C's rows are thrown away", "price: a prefill of", "everything C had"),
        ("Swap", "park in host memory", [4, 4, 4, 4, 4, 2], 4,
         "C's rows wait in host memory", "price: its bytes, over", "the link, twice"),
    ]
    for c, (title, sub, rows, victim, what, p1, p2) in enumerate(cols):
        x = 20 + c * 236
        f.text(x, 24, title, "f-lbl head")
        f.text(x, 44, sub, "f-lbl small mute")
        for b in range(n):
            bx = x + b * (size * cell + 3)
            hot = victim is not None and b >= victim
            for r_ in range(size):
                used = r_ < rows[b]
                cls = "f-cell hot" if used and hot else "f-cell cached" if used else "f-cell waste"
                f.rect(bx + r_ * cell, 60, cell, 22, cls if c == 0 or used else "f-cell")
            _outline(f, bx, 60, size * cell, 22)
        mid = x + (4.5 * (size * cell + 3) if victim else 3 * (size * cell + 3))
        if victim is None:
            f.text(x, 102, "grey: set aside, still unused", "f-lbl small mute")
            f.rect(x, 126, 208, 44, "f-box soft")
            f.text(x + 104, 153, what, "f-lbl small", "middle")
        else:
            f.wire([(mid - 14, 84), (mid - 14, 125)])
            f.rect(x, 126, 208, 44, "f-box soft")
            f.text(x + 104, 153, what, "f-lbl small", "middle")
            f.wire([(mid + 14, 125), (mid + 14, 85)])
            f.text(mid - 22, 108, "out", "f-lbl small mute", "end")
            f.text(mid + 22, 108, "back", "f-lbl small mute")
        f.text(x, 198, p1, "f-lbl")
        f.text(x, 218, p2, "f-lbl")
    f.swatch(20, 254, "f-cell cached", "stored rows")
    f.swatch(150, 254, "f-cell hot", "the rows of the sequence that gives way")
    return f


def machines(rate: float) -> Fig:
    """Two memories joined by a link, against one memory shared by the CPU and the GPU."""
    f = Fig(720, 204, "Swapping on a machine with two memories and on one with a single memory")
    f.text(20, 22, "Two memories, joined by a link", "f-lbl head")
    f.box(20, 44, 120, 96, "GPU memory", "the block pool")
    f.box(230, 44, 120, 96, "host memory", "much larger")
    f.wire([(141, 80), (229, 80)])
    f.wire([(229, 106), (141, 106)])
    f.text(185, 70, "out", "f-lbl small", "middle")
    f.text(185, 124, "back", "f-lbl small", "middle")
    f.rect(100, 54, 30, 14, "f-cell hot")
    f.rect(240, 54, 30, 14, "f-cell hot")
    f.text(20, 166, f"The link carried {rate:.0f} GB/s here.", "f-lbl small")
    f.text(20, 186, "A copy out frees GPU memory for someone else.", "f-lbl small")

    f.text(400, 22, "One memory, shared", "f-lbl head")
    f.rect(400, 44, 300, 96, "f-box")
    f.rect(410, 80, 130, 50, "f-box soft")
    f.rect(560, 80, 130, 50, "f-box soft")
    f.text(550, 66, "the same memory chips", "f-lbl small mute", "middle")
    f.text(475, 122, "the block pool", "f-lbl small", "middle")
    f.text(625, 122, "the swap copy", "f-lbl small", "middle")
    f.rect(500, 86, 30, 14, "f-cell hot")
    f.rect(570, 86, 30, 14, "f-cell hot")
    f.wire([(531, 93), (569, 93)])
    f.text(400, 166, "The copy takes time and frees nothing:", "f-lbl small")
    f.text(400, 186, "the room it empties, it fills next door.", "f-lbl small")
    return f


def grouped(label, groups, series, ylabel, xlabel, fmt="{:.0f}") -> Fig:
    """Bars side by side: series is a list of (name, values, css class)."""
    ymax = charts.nice_max(max(max(v) for _, v, _ in series))
    f, (x0, x1, y0, y1) = charts._frame(label, ylabel, xlabel, ymax)
    f.h += 30  # room for the key under the axis label
    slot = (x1 - x0) / len(groups)
    bw = slot * 0.8 / len(series)
    for g, lab in enumerate(groups):
        for s, (_, values, cls) in enumerate(series):
            bh = (y0 - y1) * values[g] / ymax
            bx = x0 + g * slot + slot * 0.1 + s * bw
            f.rect(bx, y0 - bh, bw - 4, bh, cls)
            f.text(bx + (bw - 4) / 2, y0 - bh - 6, fmt.format(values[g]), "f-tick strong", "middle")
        f.text(x0 + g * slot + slot / 2, y0 + 18, lab, "f-tick", "middle")
    x = x0
    for name, _, cls in series:
        f.rect(x, f.h - 22, 14, 14, cls)
        _outline(f, x, f.h - 22, 14, 14)
        f.text(x + 20, f.h - 10, name, "f-lbl small")
        x += 20 + 7.2 * len(name) + 22
    return f


def time_split(r: dict) -> Fig:
    """One bar per policy, as long as its run, cut into what the time was spent on."""
    parts = [("prefill_ms", "f-cell", "first prefill"), ("decode_ms", "f-cell cached", "decode"),
             ("back", "f-cell hot", "bringing sequences back"), ("other", "f-cell mask", "bookkeeping")]
    runs = [(p, r[p]) for p in ("reserve", "recompute", "swap")]
    longest = max(run["seconds"] for _, run in runs)
    x0, w = 110, 520
    f = Fig(720, 226, "Where the time of each run went")
    for i, (name, run) in enumerate(runs):
        y = 20 + i * 52
        f.text(x0 - 12, y + 20, name, "f-lbl", "end")
        split = {"prefill_ms": run["prefill_ms"], "decode_ms": run["decode_ms"],
                 "back": run["lost_ms"]}
        split["other"] = max(0.0, run["seconds"] * 1000 - sum(split.values()))
        x = x0
        for key, cls, _ in parts:
            pw = split[key] / (longest * 1000) * w
            f.rect(x, y, pw, 30, cls)
            x += pw
        _outline(f, x0, y, x - x0, 30)
        f.text(x + 8, y + 20, f"{run['seconds']:.1f} s", "f-tick strong")
    x = 20
    for _, cls, text in parts:
        f.rect(x, 190, 14, 14, cls)
        _outline(f, x, 190, 14, 14)
        f.text(x + 20, 202, text, "f-lbl small")
        x += 20 + 7.0 * len(text) + 24
    return f


def layers_figure(r: dict, offloaded: int) -> Fig:
    """The cache of every layer, drawn as one slice each, with the offloaded ones set apart."""
    L = r["layers"]
    f = Fig(720, 178, "Which layers keep their cache on the GPU")
    w, x0 = 20, 30
    f.tag(x0, 8, "GPU memory")
    f.tag(x0 + (L - offloaded) * (w + 3) + 20, 8, "host memory")
    for i in range(L):
        far = i >= L - offloaded
        x = x0 + i * (w + 3) + (20 if far else 0)
        f.rect(x, 40, w, 56, "f-cell hot" if far else "f-cell cached")
        _outline(f, x, 40, w, 56)
    f.swatch(x0, 122, "f-cell cached", f"layers 1 to {L - offloaded}: rows are read where they lie")
    f.swatch(x0, 144, "f-cell hot",
             f"layers {L - offloaded + 1} to {L}: rows cross the link for every generated token")
    f.text(x0, 168, "Each slice is the keys and values of one layer for the whole context: "
           f"{r['layer_bytes'] / 2**20:.0f} MB here.", "f-lbl small mute")
    return f


def keyed(f: Fig, names) -> Fig:
    """Add a key under a two-line chart: the first series is drawn in ink, the second in marigold."""
    f.h += 28
    x = 66
    for name, cls in zip(names, ("f-bar ink", "f-bar"), strict=True):
        f.rect(x, f.h - 22, 14, 14, cls)
        f.text(x + 20, f.h - 10, name, "f-lbl small")
        x += 20 + 7.2 * len(name) + 22
    return f


def clear_labels(f: Fig) -> Fig:
    """Give the value labels of a chart a white edge, so that a grid line behind one does not cut it."""
    edge = ' style="paint-order:stroke;stroke:var(--white);stroke-width:4px;stroke-linejoin:round"'
    f.o = [s.replace('class="f-tick strong"', 'class="f-tick strong"' + edge) for s in f.o]
    return f


def figures(result) -> dict:
    tiny = result("spark", CH, "01_pool_runs_dry")
    cost = result("a100", CH, "03_recompute_or_swap")["rows"]
    over = result("a100", CH, "04_overload")
    head = result("a100", CH, "05_headroom")["rows"]
    off = result("a100", CH, "06_offload")
    off_spark = result("spark", CH, "06_offload")
    del tiny
    return {
        "c13_choices": choices(),
        "c13_machines": machines(max(r["in_pinned_gb_s"] for r in cost)),
        "c13_comeback": clear_labels(grouped(
            "Time to bring one sequence back, by context length",
            [f"{r['tokens']:,}" for r in cost],
            [("recompute", [r["recompute_ms"] for r in cost], "f-bar ink"),
             ("swap, ordinary memory", [r["out_plain_ms"] + r["in_plain_ms"] for r in cost],
              "f-cell waste"),
             ("swap, pinned memory", [r["out_pinned_ms"] + r["in_pinned_ms"] for r in cost],
              "f-bar")],
            "milliseconds, out and back", "tokens in the context")),
        "c13_time_split": time_split(over),
        "c13_headroom": keyed(charts.line_chart(
            "Time spent bringing sequences back, by admission headroom",
            [f"{h['headroom']:.0%}" for h in head],
            [("recompute", [h["recompute"]["lost_ms"] for h in head], "a"),
             ("swap", [h["swap"]["lost_ms"] for h in head], "b")],
            "ms bringing sequences back", "share of the pool kept free at admission",
            end_labels=False), ["recompute", "swap"]),
        "c13_throughput": keyed(charts.line_chart(
            "Tokens per second, by admission headroom",
            [f"{h['headroom']:.0%}" for h in head],
            [("recompute", [h["recompute"]["tokens_per_s"] for h in head], "a"),
             ("swap", [h["swap"]["tokens_per_s"] for h in head], "b")],
            "tokens per second", "share of the pool kept free at admission", end_labels=False),
            ["recompute", "swap"]),
        "c13_layers": layers_figure(off, 7),
        "c13_offload": clear_labels(grouped(
            "Time per token with part of the cache in host memory",
            [str(r["offloaded"]) for r in off["rows"]],
            [("A100 server", [r["ms"] for r in off["rows"]], "f-bar"),
             ("DGX Spark", [r["ms"] for r in off_spark["rows"]], "f-bar ink")],
            "ms per generated token", f"layers, of {off['layers']}, with their cache in host memory")),
        "c13_preempt_flow": flow("What the server does when the pool is dry", [
            ("Who needs a block?", "sequences whose last block is full"),
            ("Is the pool short?", "more blocks needed than free"),
            ("Pick who gives way", "the newest running sequence"),
            ("Swap out, or forget", "copy its rows to host, or drop them"),
            ("Front of the line", "it comes back before any newcomer"),
            ("Hand out the blocks", "one to each sequence that asked")], loop=(2, 5)),
    }


def animations(result) -> dict:
    tiny = result("spark", CH, "01_pool_runs_dry")
    n = len(tiny["swap"]["history"])
    return {"c13_pool": [(_pool_frame(tiny, i), _caption(tiny, i)) for i in range(n)]}


PANELS = {
    "c13_preempt": ("c13_preempt_flow", f"{DIR}/overload_server.py",
                    ("# 2. Every running sequence", "s.blocks += pool.take(1)"),
                    {1: ["full = [s for s in running", "if s.length == len"], 2: ["while len(full)"],
                     3: ["victim = running.pop()", "if victim in full", "full.remove"],
                     4: ['if policy == "swap"', "swap_out", "pool.give(gone)", "# the rows",
                         "victim.length = 0", "victim.blocks = []", "else:", "moved",
                         "spent"],
                     5: ["waiting.appendleft"], 6: ["for s in full", "pool.take(1)"]}, "code-wide"),
}

LISTINGS = {
    "c13_swap": (f"{DIR}/swap_pool.py", ("def swap_out", "return blocks")),
    "c13_admit": (f"{DIR}/overload_server.py", ("# 1. Admit from the head", 'events.append(("in"')),
    "c13_offload_loop": (f"{DIR}/06_offload.py", ("for i, layer in enumerate", "logits = model(")),
}

OUTPUTS = {
    "c13_tiny": ("spark", CH, "01_pool_runs_dry"),
    "c13_same": ("spark", CH, "02_same_answer"),
    "c13_cost": ("a100", CH, "03_recompute_or_swap"),
    "c13_overload": ("a100", CH, "04_overload"),
    "c13_headroom": ("a100", CH, "05_headroom"),
    "c13_offload": ("a100", CH, "06_offload"),
}


def _n(v: float) -> str:
    return f"{v:.0f}" if abs(v) >= 100 else f"{v:.1f}"


def variables(result) -> dict:
    tiny = result("spark", CH, "01_pool_runs_dry")
    same = result("spark", CH, "02_same_answer")
    size, nb = tiny["block_size"], tiny["pool_blocks"]
    up = lambda rows: -(-rows // size)  # noqa: E731
    reqs = {q["name"]: q for q in tiny["requests"]}
    hist = tiny["swap"]["history"]
    out_pass = next(h["step"] for h in hist if any(k == "out" for k, _ in h["events"]))
    back_pass = next(h["step"] for h in hist[out_pass:] if any(k == "in" for k, _ in h["events"]))
    extra = {
        "prompt_rows": sum(q["prompt"] for q in reqs.values()),
        "prompt_blocks": sum(up(q["prompt"]) for q in reqs.values()),
        "spare_blocks": nb - sum(up(q["prompt"]) for q in reqs.values()),
        "a_worst_rows": reqs["A"]["prompt"] + reqs["A"]["limit"],
        "a_worst_blocks": up(reqs["A"]["prompt"] + reqs["A"]["limit"]),
        "b_worst_blocks": up(reqs["B"]["prompt"] + reqs["B"]["limit"]),
        "left_blocks": nb - up(reqs["A"]["prompt"] + reqs["A"]["limit"]),
        "out_pass": out_pass, "dry_pass": out_pass - 1, "back_pass": back_pass,
    }
    v: dict = {"tiny": {
        **extra,
        "blocks": tiny["pool_blocks"], "block": tiny["block_size"],
        "rows": tiny["pool_blocks"] * tiny["block_size"],
        "want": sum(q["prompt"] + q["answer"] - 1 for q in tiny["requests"]),
        "reserve_passes": tiny["reserve"]["passes"], "swap_passes": tiny["swap"]["passes"],
        "recomputed": tiny["recompute"]["recomputed_tokens"],
        "bytes": f"{tiny['swap']['bytes_moved']:,}",
        **{f"{q['name'].lower()}_{k}": q[k] for q in tiny["requests"] for k in ("prompt", "limit", "answer")},
        **{f"{q['name'].lower()}_final": q["prompt"] + q["answer"] - 1 for q in tiny["requests"]},
    }, "same": {"gap": f"{same['recompute']['gap']:.0e}", "steps": same["steps"],
                "leave_at": same["leave_at"]}}
    for m in ("a100", "spark"):
        cost = result(m, CH, "03_recompute_or_swap")["rows"]
        over = result(m, CH, "04_overload")
        head = result(m, CH, "05_headroom")["rows"]
        off = result(m, CH, "06_offload")
        d: dict = {"cost": {}, "over": {}, "head": {}, "off": {}}
        for r in cost:
            pin = r["out_pinned_ms"] + r["in_pinned_ms"]
            plain = r["out_plain_ms"] + r["in_plain_ms"]
            d["cost"][f"s{r['tokens']}"] = {
                "mb": f"{r['bytes'] / 2**20:,.0f}", "recompute": _n(r["recompute_ms"]),
                "plain": _n(plain), "pinned": _n(pin), "in_pinned": _n(r["in_pinned_ms"]),
                "out_pinned": _n(r["out_pinned_ms"]), "rate": _n(r["in_pinned_gb_s"]),
                "out_rate": _n(r["bytes"] / 2**30 / (r["out_pinned_ms"] / 1000)),
                "ratio": _n(r["recompute_ms"] / pin), "plain_ratio": _n(plain / pin)}
        d["cost"]["best_rate"] = f"{max(r['in_pinned_gb_s'] for r in cost):.0f}"
        for p in ("reserve", "recompute", "swap"):
            run = over[p]
            d["over"][p] = {
                "seconds": _n(run["seconds"]), "tps": f"{run['tokens_per_s']:,.0f}",
                "batch": _n(run["batch"]), "preempted": f"{run['preempted']:,}",
                "recomputed": f"{run['recomputed_tokens']:,}",
                "mb": f"{run['bytes_moved'] / 2**20:,.0f}", "lost_ms": f"{run['lost_ms']:,.0f}",
                "lost_pct": _n(100 * run["lost_ms"] / (run["seconds"] * 1000)),
                "first": f"{run['first_token_median_s']:.2f}",
                "pause_median": f"{run['pause_median_ms']:.0f}",
                "pause_worst": f"{run['pause_worst_ms']:,.0f}", "passes": f"{run['passes']:,}",
                "pass_ms": _n(run["decode_ms"] / run["passes"])}
        d["over"].update(
            rows=f"{over['pool_blocks'] * over['block_size']:,}", needed=f"{over['rows_needed']:,}",
            requests=over["requests"], headroom=f"{over['headroom']:.0%}",
            over=_n(over["rows_needed"] / (over["pool_blocks"] * over["block_size"])),
            swap_gain=_n(over["reserve"]["seconds"] / over["swap"]["seconds"]),
            recompute_gain=_n(over["reserve"]["seconds"] / over["recompute"]["seconds"]),
            per_recompute=_n(over["recompute"]["lost_ms"] / max(1, over["recompute"]["preempted"])),
            per_swap=_n(over["swap"]["lost_ms"] / max(1, over["swap"]["preempted"])),
            tokens=f"{over['swap']['tokens']:,}")
        for h in head:
            d["head"][f"h{round(h['headroom'] * 100)}"] = {
                p: {"preempted": f"{h[p]['preempted']:,}", "lost_ms": f"{h[p]['lost_ms']:,.0f}",
                    "tps": f"{h[p]['tokens_per_s']:,.0f}", "batch": _n(h[p]["batch"]),
                    "recomputed": f"{h[p]['recomputed_tokens']:,}"}
                for p in ("recompute", "swap")}
        best = max(head, key=lambda h: h["swap"]["tokens_per_s"])
        d["head"]["best"] = f"{best['headroom']:.0%}"
        base = off["rows"][0]["ms"]
        for r in off["rows"]:
            d["off"][f"l{r['offloaded']}"] = {
                "ms": _n(r["ms"]), "mb": f"{r['bytes_per_step'] / 2**20:,.0f}",
                "slower": _n(r["ms"] / base), "tps": _n(1000 / r["ms"])}
        rate = max(r["in_pinned_gb_s"] for r in cost)
        d["off"].update(equal_mb=f"{round(base * rate * 1.024, -1):,.0f}",
                        layers=off["layers"], tokens=f"{off['tokens']:,}",
                        layer_mb=f"{off['layer_bytes'] / 2**20:.0f}")
        v[m] = d
    return {"c13": v}
